<template>
  <div class="layout">
    <header class="layout-header">
      <div class="title">无人机人员检测管理平台</div>
      <div class="user">
        <span>{{ username || 'admin' }}</span>
        <el-button size="small" plain @click="onLogout">退出</el-button>
      </div>
    </header>
    <nav class="layout-nav">
      <el-menu :default-active="route.path" mode="horizontal" router :ellipsis="false">
        <el-menu-item index="/alarm">告警监测</el-menu-item>
        <el-menu-item index="/map">地图总览</el-menu-item>
        <el-menu-item index="/record">检测记录</el-menu-item>
        <el-menu-item index="/device">设备与视频流</el-menu-item>
      </el-menu>
    </nav>
    <main class="layout-main">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { logout, fetchMe } from '../api'
import { clearAuth, setUsername, getUsername } from '../store/auth'
import { connectAlarmWs } from '../composables/useAlarmWs'
import { emit } from '../utils/bus'
import { typeName } from '../utils/format'

const route = useRoute()
const router = useRouter()
const username = ref(getUsername())
let disconnectWs = null

onMounted(async () => {
  // 已有 token 时拉取当前用户名
  try {
    const r = await fetchMe()
    username.value = r.data.username
    setUsername(r.data.username)
  } catch (e) {
    // 401 已由请求层清登录态并跳转
  }
  // 全局告警推送：toast 提示并通知各视图刷新
  disconnectWs = connectAlarmWs((m) => {
    ElMessage({
      type: 'warning',
      message: `【${typeName(m.alarm_type)}】${m.device_id} 检出 ${m.count} 人`,
    })
    emit('alarm', m)
  })
})

onUnmounted(() => {
  if (disconnectWs) disconnectWs()
})

async function onLogout() {
  try {
    await logout()
  } catch (e) {
    // 忽略登出接口异常，本地照常清理
  }
  clearAuth()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  min-height: 100vh;
}
.layout-header {
  background: var(--card);
  border-bottom: 1px solid var(--line);
  padding: 14px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.layout-header .title {
  font-size: 16px;
  font-weight: 600;
}
.layout-header .user {
  color: var(--muted);
  font-size: 13px;
  display: flex;
  gap: 12px;
  align-items: center;
}
.layout-nav {
  background: var(--card);
  border-bottom: 1px solid var(--line);
  padding: 0 24px;
}
.layout-main {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}
:deep(.el-menu--horizontal) {
  border-bottom: none;
}
</style>
