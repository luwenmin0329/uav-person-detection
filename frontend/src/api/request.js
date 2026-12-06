import { getToken, clearAuth } from '../store/auth'

// 统一 fetch 封装：自动带 Bearer，401 清登录态并跳登录页
export async function request(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) }
  const token = getToken()
  if (token) headers['Authorization'] = 'Bearer ' + token

  const resp = await fetch(path, { headers, ...opts })
  if (resp.status === 401) {
    clearAuth()
    if (location.pathname !== '/login') location.href = '/login'
    throw new Error('登录已过期，请重新登录')
  }
  const data = await resp.json()
  if (!resp.ok) throw new Error(data.detail || '请求失败')
  return data
}

// CSV 导出：fetch 带 Bearer 拿 blob，临时 a 标签触发下载
export async function downloadCsv(url, filename) {
  let resp
  try {
    const headers = getToken() ? { Authorization: 'Bearer ' + getToken() } : {}
    resp = await fetch(url, { headers })
  } catch (e) {
    throw new Error('导出失败：网络异常')
  }
  if (resp.status === 401) {
    clearAuth()
    location.href = '/login'
    throw new Error('登录已过期')
  }
  if (!resp.ok) throw new Error('导出失败')
  const blob = await resp.blob()
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
