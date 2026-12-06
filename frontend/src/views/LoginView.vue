<template>
  <div class="login-wrap">
    <el-card class="login-card">
      <h1>无人机人员检测管理平台</h1>
      <p class="muted">请登录后进入管理端</p>
      <el-form @submit.prevent="onLogin">
        <el-form-item>
          <el-input v-model="username" placeholder="账号" autocomplete="username" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password"
            type="password"
            placeholder="请输入密码"
            show-password
            autocomplete="current-password"
            @keyup.enter="onLogin"
          />
        </el-form-item>
        <el-button type="primary" :loading="loading" style="width: 100%" @click="onLogin">
          登 录
        </el-button>
        <div v-if="err" class="err">{{ err }}</div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login } from '../api'
import { setAuth } from '../store/auth'

const router = useRouter()
const username = ref('')
const password = ref('')
const loading = ref(false)
const err = ref('')

async function onLogin() {
  if (!username.value.trim() || !password.value) {
    err.value = '请输入账号和密码'
    return
  }
  loading.value = true
  err.value = ''
  try {
    const r = await login(username.value.trim(), password.value)
    setAuth(r.data.token, r.data.username)
    ElMessage.success('登录成功')
    router.push('/alarm')
  } catch (e) {
    err.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
.login-card {
  width: 340px;
  border-radius: 16px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.08);
}
.login-card h1 {
  font-size: 18px;
  margin-bottom: 4px;
}
.login-card p {
  margin-bottom: 20px;
  font-size: 13px;
}
.err {
  color: var(--red);
  margin-top: 12px;
  font-size: 13px;
  min-height: 18px;
}
</style>
