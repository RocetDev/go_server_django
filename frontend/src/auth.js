/**
 * Состояние аутентификации: реактивный объект + операции
 * регистрации / входа / выхода.
 */
import { reactive } from 'vue'
import { api, clearTokens, getAccess, setTokens } from './api.js'

export const auth = reactive({ user: null, ready: false })

/** При старте приложения: если есть токен — подтягиваем профиль. */
export async function initAuth() {
  if (getAccess()) {
    try {
      auth.user = await api('/api/profile/')
    } catch {
      auth.user = null
    }
  }
  auth.ready = true
}

export async function login(username, password) {
  const data = await api('/api/auth/login/', {
    method: 'POST',
    body: { username, password },
  })
  setTokens(data.access, data.refresh)
  auth.user = await api('/api/profile/')
}

export async function register(username, password) {
  await api('/api/auth/register/', {
    method: 'POST',
    body: { username, password },
  })
  // после регистрации сразу входим
  await login(username, password)
}

export function logout() {
  clearTokens()
  auth.user = null
}
