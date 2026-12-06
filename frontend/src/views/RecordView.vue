<template>
  <div>
    <div class="toolbar">
      <span>设备号</span>
      <el-input v-model="deviceId" placeholder="留空全部" clearable style="width: 160px" @keyup.enter="resetPage" />
      <el-button @click="resetPage">查询</el-button>
      <el-button @click="exportCsv">导出 CSV</el-button>
    </div>

    <el-alert v-if="error" :title="`加载失败：${error}`" type="error" :closable="false" style="margin-bottom: 12px" />

    <div class="page-card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column label="时间" prop="timestamp" min-width="160">
          <template #default="{ row }"><span class="muted">{{ row.timestamp }}</span></template>
        </el-table-column>
        <el-table-column label="设备" prop="device_id" min-width="120" />
        <el-table-column label="人数" prop="count" width="80" />
        <el-table-column label="最高置信" width="100">
          <template #default="{ row }">{{ row.max_conf != null ? row.max_conf : '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <span :class="row.status === 'alarm' ? 'st-pending' : 'muted'">
              {{ row.status === 'alarm' ? '告警' : '正常' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="截图" width="100">
          <template #default="{ row }">
            <img v-if="row.image_path" class="thumb" :src="'/uploads/' + row.image_path" @click="showImg(row.image_path)" />
            <span v-else class="muted">无图</span>
          </template>
        </el-table-column>
        <template #empty>暂无记录</template>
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

    <ImgPreview v-model="imgVisible" :src="imgSrc" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchRecords, recordExportUrl } from '../api'
import { downloadCsv } from '../api/request'
import { ts } from '../utils/format'
import ImgPreview from '../components/ImgPreview.vue'

const pageSize = 10
const deviceId = ref('')
const list = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)
const error = ref('')

const imgVisible = ref(false)
const imgSrc = ref('')

async function loadRecords() {
  loading.value = true
  error.value = ''
  try {
    const r = await fetchRecords({ device_id: deviceId.value.trim(), page: page.value, page_size: pageSize })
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
  loadRecords()
}

function goPage(p) {
  page.value = p
  loadRecords()
}

function exportCsv() {
  downloadCsv(recordExportUrl({ device_id: deviceId.value.trim() }), 'records_' + ts() + '.csv')
    .then(() => ElMessage.success('已导出 CSV'))
    .catch((e) => ElMessage.error(e.message))
}

function showImg(path) {
  imgSrc.value = '/uploads/' + path
  imgVisible.value = true
}

onMounted(loadRecords)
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
.st-pending { color: var(--red); }
</style>
