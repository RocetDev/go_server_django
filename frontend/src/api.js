/**
 * API-клиент: fetch-обёртка над Django REST API с JWT.
 * Хранит токены в localStorage, при 401 пробует обновить access-токен.
 */

// Адрес backend-контейнера. Фронтенд и бэкенд — разные контейнеры на разных
// портах, поэтому берём hostname из адресной строки страницы: если сайт
// открыт на localhost — API на localhost:8000, если по IP из локальной
// сети — на http://<этот же IP>:8000. Можно переопределить при сборке:
// VITE_API_URL=http://... npm run build
export const API_BASE = import.meta.env.VITE_API_URL || `http://${location.hostname}:8000`

const ACCESS_KEY = 'go_access'
const REFRESH_KEY = 'go_refresh'

export function getAccess() { return localStorage.getItem(ACCESS_KEY) }
export function getRefresh() { return localStorage.getItem(REFRESH_KEY) }
export function setTokens(access, refresh) {
  localStorage.setItem(ACCESS_KEY, access)
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
}
export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

/**
 * Универсальный запрос.
 * @param {string} path  например '/api/profile/'
 * @param {object} opts  { method, body, form } form=true => body это FormData
 */
export async function api(path, { method = 'GET', body, form = false } = {}) {
  const headers = {}
  if (getAccess()) headers['Authorization'] = `Bearer ${getAccess()}`
  if (body && !form) headers['Content-Type'] = 'application/json'

  let resp = await fetch(API_BASE + path, {
    method,
    headers,
    body: form ? body : body ? JSON.stringify(body) : undefined,
  })

  // access истёк — пробуем обновить и повторить запрос один раз
  if (resp.status === 401 && getRefresh()) {
    const ok = await refreshTokens()
    if (ok) {
      headers['Authorization'] = `Bearer ${getAccess()}`
      resp = await fetch(API_BASE + path, {
        method, headers,
        body: form ? body : body ? JSON.stringify(body) : undefined,
      })
    }
  }

  if (resp.status === 204) return null
  const data = await resp.json().catch(() => null)
  if (!resp.ok) {
    throw new ApiError(data?.detail || data || `HTTP ${resp.status}`, resp.status)
  }
  return data
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

async function refreshTokens() {
  try {
    const resp = await fetch(API_BASE + '/api/auth/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: getRefresh() }),
    })
    if (!resp.ok) { clearTokens(); return false }
    const data = await resp.json()
    setTokens(data.access, data.refresh)
    return true
  } catch {
    clearTokens()
    return false
  }
}
