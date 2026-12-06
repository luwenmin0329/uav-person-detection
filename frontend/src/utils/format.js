// 场景码 → 中文名
export const TYPE_NAME = {
  search: '应急搜救',
  intrusion: '低空安防',
  crowd: '人流监测',
}

export function typeName(code) {
  return TYPE_NAME[code] || code || '-'
}

// 取 boxes 数组中的最高置信度
export function maxConf(boxes) {
  return (boxes || []).reduce((m, b) => Math.max(m, b.conf || 0), 0)
}

// CSV / 文件时间戳后缀：YYYYMMDD_HHmmss
export function ts() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
}

// HTML 转义（用于地图 popup 等 innerHTML 拼接）
export function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]))
}
