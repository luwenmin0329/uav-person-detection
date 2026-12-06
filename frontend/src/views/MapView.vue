<template>
  <div>
    <div class="map-legend">
      <span><span class="dot dot-dev"></span>在线/在册设备</span>
      <span><span class="dot dot-alarm"></span>待处置告警</span>
      <span><span class="dot dot-done"></span>已处置告警</span>
      <span><span class="legend-line"></span>历史航线</span>
      <span><span class="legend-fence"></span>电子围栏</span>
      <el-button style="margin-left: auto" @click="loadMapPoints">刷新点位</el-button>
    </div>
    <div ref="mapEl" class="map-box"></div>
    <ImgPreview v-model="imgVisible" :src="imgSrc" />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import L from 'leaflet'
import { fetchDevices, fetchAlarms, fetchRecords } from '../api'
import { typeName, maxConf, esc } from '../utils/format'
import { on } from '../utils/bus'
import ImgPreview from '../components/ImgPreview.vue'

const mapEl = ref(null)
const imgVisible = ref(false)
const imgSrc = ref('')

let map = null
let mapLayer = null
let trackLayer = null
let fenceLayer = null

const DEFAULT_CENTER = [22.5431, 114.0579] // 深圳 [lat, lng]
// 示范围栏（禁入区），后续可挪到后端配置表
const FENCE = [
  [22.546, 114.054], [22.546, 114.062],
  [22.54, 114.062], [22.54, 114.054],
]

function initMap() {
  if (map) return
  map = L.map(mapEl.value).setView(DEFAULT_CENTER, 11)
  L.tileLayer('https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}', {
    subdomains: ['1', '2', '3', '4'],
    maxZoom: 19,
    attribution: '© 高德地图',
  }).addTo(map)
  fenceLayer = L.layerGroup().addTo(map)
  trackLayer = L.layerGroup().addTo(map)
  mapLayer = L.layerGroup().addTo(map)

  L.polygon(FENCE, {
    color: '#dc2626', weight: 2, dashArray: '6 4', fillColor: '#dc2626', fillOpacity: 0.08,
  })
    .bindPopup('<div><strong>电子围栏 · 禁入区</strong><br><span class="muted">示范围栏，越界告警判定为后续迭代</span></div>')
    .addTo(fenceLayer)

  // popup 内截图点击放大（事件委托）
  mapEl.value.addEventListener('click', (e) => {
    const img = e.target.closest('img.map-shot')
    if (img) showImg(img.dataset.path)
  })
}

function dotIcon(color) {
  return L.divIcon({
    className: '',
    html: `<div style="width:14px;height:14px;border-radius:50%;background:${color};border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.4)"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
    popupAnchor: [0, -7],
  })
}

function validCoord(x) {
  return x.lng != null && x.lat != null && Number(x.lng) !== 0 && Number(x.lat) !== 0
}

async function loadMapPoints() {
  if (!map) return
  mapLayer.clearLayers()
  trackLayer.clearLayers()
  let devs = [], alarms = [], recs = []
  try {
    const rd = await fetchDevices(); devs = rd.data || []
    const ra = await fetchAlarms({ page_size: 100 }); alarms = ra.data.list || []
    const rr = await fetchRecords({ page_size: 100 }); recs = rr.data.list || []
  } catch (e) {
    return
  }
  const pts = []

  devs.forEach((d) => {
    if (!validCoord(d)) return
    const online = d.status === 'online'
    const html = `<div><strong>${esc(d.device_id)}</strong><br>`
      + `<span class="${online ? 'st-handled' : 'muted'}">${online ? '在线' : '离线'}</span><br>`
      + `<span class="muted">${esc(d.location || '未命名点位')}</span></div>`
    L.marker([d.lat, d.lng], { icon: dotIcon(online ? '#1f5eff' : '#9ca3af') })
      .bindPopup(html).addTo(mapLayer)
    pts.push([d.lat, d.lng])
  })

  alarms.forEach((a) => {
    if (!validCoord(a)) return
    const done = a.status === 'handled'
    const c = maxConf(a.boxes)
    const img = a.image_path
      ? `<img class="map-shot" data-path="${esc(a.image_path)}" src="/uploads/${esc(a.image_path)}" style="width:160px;border-radius:8px;margin-top:6px;cursor:pointer">`
      : ''
    const html = `<div><strong>${esc(typeName(a.alarm_type))}</strong> · `
      + `<span class="${done ? 'st-handled' : 'st-pending'}">${done ? '已处置' : '待处置'}</span><br>`
      + `<span class="muted">${esc(a.timestamp)} · ${esc(a.device_id)}</span><br>`
      + `检出 ${a.count} 人${c > 0 ? ' · 置信 ' + c.toFixed(3) : ''}${img}</div>`
    L.marker([a.lat, a.lng], { icon: dotIcon(done ? '#16a34a' : '#dc2626') })
      .bindPopup(html).addTo(mapLayer)
    pts.push([a.lat, a.lng])
  })

  // 历史航线：按设备聚合记录点位，按时间排序连线
  const byDev = {}
  recs.forEach((r) => { if (validCoord(r)) (byDev[r.device_id] = byDev[r.device_id] || []).push(r) })
  Object.keys(byDev).forEach((dev) => {
    const arr = byDev[dev].sort((x, y) => String(x.timestamp).localeCompare(String(y.timestamp)))
    const latlngs = arr.map((r) => [r.lat, r.lng])
    if (latlngs.length >= 2) {
      L.polyline(latlngs, { color: '#1f5eff', weight: 2, opacity: 0.45 })
        .bindTooltip(`航线 · ${dev}（${arr.length} 个点位）`)
        .addTo(trackLayer)
    }
  })

  if (pts.length) map.fitBounds(pts, { padding: [40, 40], maxZoom: 15 })
}

function showImg(path) {
  imgSrc.value = '/uploads/' + path
  imgVisible.value = true
}

let offAlarm = null
onMounted(async () => {
  await nextTick()
  initMap()
  loadMapPoints()
  offAlarm = on('alarm', () => loadMapPoints())
})

onUnmounted(() => {
  if (offAlarm) offAlarm()
  if (map) { map.remove(); map = null }
})
</script>

<style scoped>
.map-legend {
  display: flex;
  gap: 18px;
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 13px;
  align-items: center;
  flex-wrap: wrap;
}
.map-box {
  height: 520px;
  border-radius: 14px;
  border: 1px solid var(--line);
}
.dot {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.dot-dev { background: var(--primary); }
.dot-alarm { background: var(--red); }
.dot-done { background: var(--green); }
.legend-line {
  display: inline-block;
  width: 18px;
  border-top: 2px solid var(--primary);
  margin-right: 6px;
  vertical-align: middle;
}
.legend-fence {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px dashed var(--red);
  background: rgba(220, 38, 38, 0.08);
  margin-right: 6px;
  vertical-align: middle;
}
.st-pending { color: var(--red); }
.st-handled { color: var(--green); }
</style>
