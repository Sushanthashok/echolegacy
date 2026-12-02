import axios, { type InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '../store/authStore'

export const API_BASE_URL = (import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
})

// Attach JWT token and active family context to every request
client.interceptors.request.use((config) => {
  const { token, activeFamilyId } = useAuthStore.getState()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  if (activeFamilyId) {
    config.headers['X-Family-Id'] = activeFamilyId
  }
  return config
})

let refreshPromise: Promise<string | null> | null = null

async function tryRefreshAccessToken(): Promise<string | null> {
  const { refreshToken, setTokens } = useAuthStore.getState()
  if (!refreshToken) return null

  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ access_token: string; refresh_token: string; media_token: string }>(
        `${API_BASE_URL}/auth/refresh`,
        { refresh_token: refreshToken }
      )
      .then((res) => {
        setTokens(res.data.access_token, res.data.refresh_token, res.data.media_token)
        return res.data.access_token
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

// Auto-refresh once on 401 before logging out cleanly
client.interceptors.response.use(
  (res) => res,
  async (err) => {
    const originalRequest = err.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined
    const url = originalRequest?.url || ''
    const isAuthRoute = url.includes('/auth/login') || url.includes('/auth/refresh') || url.includes('/auth/register')

    if (err.response?.status === 401 && originalRequest && !originalRequest._retry && !isAuthRoute) {
      originalRequest._retry = true
      const newToken = await tryRefreshAccessToken()
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`
        return client(originalRequest)
      }
    }

    if (err.response?.status === 401 && !isAuthRoute) {
      useAuthStore.getState().logout()
      if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login') && !window.location.pathname.startsWith('/register')) {
        window.location.href = '/login?expired=1'
      }
    }
    return Promise.reject(err)
  }
)

export default client
