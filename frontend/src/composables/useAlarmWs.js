import { getToken } from '../store/auth'

// 连接告警 WS，返回断开函数；断线 3 秒重连
export function connectAlarmWs(onAlarm) {
  let ws = null
  let reconnectTimer = null
  let closed = false

  function connect() {
    const token = getToken()
    if (!token || closed) return
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    try {
      ws = new WebSocket(`${proto}://${location.host}/ws/alarm?token=${encodeURIComponent(token)}`)
    } catch (e) {
      reconnectTimer = setTimeout(connect, 3000)
      return
    }
    ws.onmessage = (e) => {
      let m
      try { m = JSON.parse(e.data) } catch (err) { return }
      if (m.type === 'alarm') onAlarm(m)
    }
    ws.onclose = () => {
      if (!closed) reconnectTimer = setTimeout(connect, 3000)
    }
  }

  connect()

  return () => {
    closed = true
    clearTimeout(reconnectTimer)
    if (ws) ws.close()
  }
}
