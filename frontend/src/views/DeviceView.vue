<template>
  <div class="grid">
    <div class="page-card">
      <h3 class="card-title">设备列表</h3>
      <div v-if="!devices.length" class="muted">暂无设备</div>
      <div v-for="d in devices" :key="d.device_id" class="device-item">
        <div class="row">
          <strong>{{ d.device_id }}</strong>
          <span :class="d.status === 'online' ? 'st-handled' : 'muted'">
            {{ d.status === 'online' ? '在线' : '离线' }}
          </span>
        </div>
        <div class="row muted">
          <span>{{ d.location || '未命名点位' }}</span>
          <span>{{ coord(d) }}</span>
        </div>
        <div class="row muted"><span>心跳：{{ d.last_heartbeat || '—' }}</span></div>
      </div>
    </div>

    <div class="page-card">
      <h3 class="card-title">视频流接入</h3>
      <el-form label-position="top">
        <el-form-item label="视频源">
          <el-input v-model="form.source" placeholder="RTSP 地址 / 摄像头编号 / 本地路径" />
        </el-form-item>
        <el-form-item label="设备号">
          <el-input v-model="form.device_id" placeholder="如 drone-01" style="width: 160px" />
        </el-form-item>
        <el-form-item label="场景">
          <el-select v-model="form.alarm_type" style="width: 160px">
            <el-option label="应急搜救" value="search" />
            <el-option label="低空安防" value="intrusion" />
            <el-option label="人流监测" value="crowd" />
          </el-select>
        </el-form-item>
        <el-form-item label="帧率">
          <el-input-number v-model="form.fps" :min="1" :max="25" />
        </el-form-item>
        <el-button type="primary" :loading="starting" @click="onStart">启动检测流</el-button>
      </el-form>

      <div class="stream-list">
        <div v-if="!streams.length" class="muted">当前无运行中的视频流</div>
        <div v-for="s in streams" :key="s.device_id" class="device-item">
          <div class="row">
            <strong>{{ s.device_id }}</strong>
            <span class="st-handled">运行中</span>
          </div>
          <div class="row muted">
            <span>{{ typeName(s.alarm_type) }}</span>
            <span>{{ s.fps }} fps</span>
          </div>
          <div class="row muted"><span>已处理 {{ s.frame_count }} 帧 · 当前 {{ s.current_count }} 人</span></div>
          <img class="stream-preview" :src="previewUrl(s.device_id)" @error="onImgError" />
          <div class="row" style="margin-top: 10px">
            <el-button type="danger" size="small" @click="onStop(s.device_id)">停止</el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchDevices, fetchStreamStatus, startStream, stopStream } from '../api'
import { getToken } from '../store/auth'
import { typeName } from '../utils/format'

const devices = ref([])
const streams = ref([])
const starting = ref(false)
let statusTimer = null

const form = reactive({ source: '', device_id: '', alarm_type: 'search', fps: 5 })

function coord(d) {
  return d.lng != null ? `${d.lng}, ${d.lat}` : ''
}

function previewUrl(deviceId) {
  return `/api/stream/preview/${encodeURIComponent(deviceId)}?token=${encodeURIComponent(getToken())}`
}

function onImgError(e) {
  e.target.style.display = 'none'
}

async function loadDevices() {
  try {
    const r = await fetchDevices()
    devices.value = r.data || []
  } catch (e) {
    ElMessage.error(e.message)
  }
}

async function loadStreams(silent = false) {
  try {
    const r = await fetchStreamStatus()
    streams.value = r.data || []
  } catch (e) {
    if (!silent) ElMessage.error(e.message)
  }
}

async function onStart() {
  if (!form.source.trim() || !form.device_id.trim()) {
    ElMessage.warning('视频源和设备号必填')
    return
  }
  starting.value = true
  try {
    await startStream({
      source: form.source.trim(),
      device_id: form.device_id.trim(),
      alarm_type: form.alarm_type,
      fps: Number(form.fps) || 5,
    })
    ElMessage.success('视频流已启动')
    loadStreams()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    starting.value = false
  }
}

async function onStop(deviceId) {
  try {
    await stopStream(deviceId)
    ElMessage.success('视频流已停止')
    loadStreams()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

onMounted(() => {
  loadDevices()
  loadStreams()
  statusTimer = setInterval(() => loadStreams(true), 3000)
})

onUnmounted(() => {
  if (statusTimer) clearInterval(statusTimer)
})
</script>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
@media (max-width: 900px) {
  .grid { grid-template-columns: 1fr; }
}
.card-title {
  margin-bottom: 14px;
}
.device-item {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px;
  margin-bottom: 12px;
}
.device-item .row {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
}
.stream-preview {
  width: 100%;
  border-radius: 8px;
  margin-top: 10px;
  display: block;
  background: #0f172a;
}
.stream-list {
  margin-top: 18px;
}
.st-handled { color: var(--green); }
</style>
