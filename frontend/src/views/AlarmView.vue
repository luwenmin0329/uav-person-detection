<template>
  <div>
    <div class="toolbar">
      <span>场景</span>
      <el-select v-model="filters.alarm_type" placeholder="全部" clearable style="width: 130px" @change="resetPage">
        <el-option label="全部" value="" />
        <el-option label="应急搜救" value="search" />
        <el-option label="低空安防" value="intrusion" />
        <el-option label="人流监测" value="crowd" />
      </el-select>
      <span>状态</span>
      <el-select v-model="filters.status" placeholder="全部" clearable style="width: 130px" @change="resetPage">
        <el-option label="全部" value="" />
        <el-option label="待处置" value="pending" />
        <el-option label="已处置" value="handled" />
      </el-select>
      <el-button @click="loadAlarms">刷新</el-button>
      <el-button @click="exportCsv">导出 CSV</el-button>
    </div>

    <el-alert v-if="error" :title="`加载失败：${error}`" type="error" :closable="false" style="margin-bottom: 12px" />

    <div class="page-card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column label="时间" prop="timestamp" min-width="160">
          <template #default="{ row }"><span class="muted">{{ row.timestamp }}</span></template>
        </el-table-column>
        <el-table-column label="设备" prop="device_id" min-width="120" />
        <el-table-column label="场景" min-width="100">
          <template #default="{ row }">
            <el-tag :type="tagType(row.alarm_type)" size="small">{{ typeName(row.alarm_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="人数" prop="count" width="70" />
        <el-table-column label="最高置信" width="90">
          <template #default="{ row }">{{ confText(row) }}</template>
        </el-table-column>
        <el-table-column label="截图" width="100">
          <template #default="{ row }">
            <img v-if="row.image_path" class="thumb" :src="uploadUrl(row.image_path)" @click="showImg(row.image_path)" />
            <span v-else class="muted">无图</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <span :class="row.status === 'handled' ? 'st-handled' : 'st-pending'">
              {{ row.status === 'handled' ? '已处置' : '待处置' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" size="small" @click="openHandle(row)">处置</el-button>
            <span v-else class="muted">{{ row.handler || '' }}</span>
          </template>
        </el-table-column>
        <template #empty>暂无告警</template>
      </el-table>

      <div class="pager">
        <el-pagination
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          layout="total, prev, pager, next"
          @current-change="goPage"
        />
      </div>
    </div>

    <HandleModal v-model="handleVisible" :alarm-id="currentId" @submit="submitHandle" />
    <ImgPreview v-model="imgVisible" :src="imgSrc" />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchAlarms, handleAlarm, alarmExportUrl } from '../api'
import { downloadCsv } from '../api/request'
import { typeName, maxConf, ts } from '../utils/format'
import { on } from '../utils/bus'
import HandleModal from '../components/HandleModal.vue'
import ImgPreview from '../components/ImgPreview.vue'

const pageSize = 10
const filters = ref({ alarm_type: '', status: '' })
const list = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)
const error = ref('')

const handleVisible = ref(false)
const currentId = ref(null)
const imgVisible = ref(false)
const imgSrc = ref('')

function tagType(code) {
  return { search: 'primary', intrusion: 'danger', crowd: 'warning' }[code] || 'info'
}

function confText(row) {
  const c = maxConf(row.boxes)
  return c > 0 ? c.toFixed(3) : '-'
}

function uploadUrl(p) {
  return '/uploads/' + p
}

async function loadAlarms() {
  loading.value = true
  error.value = ''
  try {
    const r = await fetchAlarms({
      alarm_type: filters.value.alarm_type,
      status: filters.value.status,
      page: page.value,
      page_size: pageSize,
    })
    list.value = r.data.list || []
    total.value = r.data.total || 0
  } catch (e) {
    error.value = e.message
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function resetPage() {
  page.value = 1
  loadAlarms()
}

function goPage(p) {
  page.value = p
  loadAlarms()
}

function exportCsv() {
  downloadCsv(
    alarmExportUrl({ alarm_type: filters.value.alarm_type, status: filters.value.status }),
    'alarms_' + ts() + '.csv',
  )
    .then(() => ElMessage.success('已导出 CSV'))
    .catch((e) => ElMessage.error(e.message))
}

function openHandle(row) {
  currentId.value = row.alarm_id
  handleVisible.value = true
}

async function submitHandle(payload) {
  try {
    await handleAlarm(currentId.value, payload)
    handleVisible.value = false
    ElMessage.success('告警已标记处置')
    loadAlarms()
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function showImg(path) {
  imgSrc.value = uploadUrl(path)
  imgVisible.value = true
}

let offAlarm = null
onMounted(() => {
  loadAlarms()
  offAlarm = on('alarm', () => loadAlarms())
})
onUnmounted(() => {
  if (offAlarm) offAlarm()
})
</script>

<style scoped>
.thumb {
  width: 72px;
  height: 44px;
  object-fit: cover;
  border-radius: 6px;
  cursor: pointer;
}
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}
.st-pending {
  color: var(--red);
}
.st-handled {
  color: var(--green);
}
</style>
