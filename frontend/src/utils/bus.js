// 极简事件总线：WS 推送跨视图通知（告警视图/地图视图订阅刷新）
const listeners = {}

export function on(evt, fn) {
  ;(listeners[evt] ||= []).push(fn)
  return () => {
    listeners[evt] = (listeners[evt] || []).filter((f) => f !== fn)
  }
}

export function emit(evt, data) {
  ;(listeners[evt] || []).forEach((f) => f(data))
}
