// 轻量认证状态：token / 当前用户名（单用户 Demo，不引 Pinia）
const KEY = 'token'

let token = localStorage.getItem(KEY) || ''
let username = ''

export function getToken() {
  return token
}

export function getUsername() {
  return username
}

export function setAuth(t, u) {
  token = t
  username = u || ''
  localStorage.setItem(KEY, t)
}

export function setUsername(u) {
  username = u || ''
}

export function clearAuth() {
  token = ''
  username = ''
  localStorage.removeItem(KEY)
}

export function isLoggedIn() {
  return !!token
}
