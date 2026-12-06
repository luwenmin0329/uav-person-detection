import { request } from './request'

// 鉴权
export const login = (username, password) =>
  request('/api/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) })

export const logout = () => request('/api/auth/logout', { method: 'POST' })

export const fetchMe = () => request('/api/auth/me')

// 告警
export const fetchAlarms = (params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  return request('/api/alarms?' + q.toString())
}

export const handleAlarm = (id, body) =>
  request(`/api/alarms/${id}/handle`, { method: 'PUT', body: JSON.stringify(body) })

// 检测记录
export const fetchRecords = (params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  return request('/api/records?' + q.toString())
}

// 设备
export const fetchDevices = () => request('/api/devices')

// 视频流
export const fetchStreamStatus = () => request('/api/stream/status')

export const startStream = (body) =>
  request('/api/stream/start', { method: 'POST', body: JSON.stringify(body) })

export const stopStream = (deviceId) =>
  request(`/api/stream/stop/${encodeURIComponent(deviceId)}`, { method: 'POST' })

// CSV 导出地址（由前端带 token 走 blob 下载）
export const alarmExportUrl = (params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  return '/api/alarms/export?' + q.toString()
}

export const recordExportUrl = (params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  return '/api/records/export?' + q.toString()
}
