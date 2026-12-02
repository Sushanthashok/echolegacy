import client from './client'
import type { FamilySummary } from './families'

export interface LoginRequest { email: string; password: string }
export interface RegisterRequest {
  email: string
  name: string
  password: string
  role?: string
  invite_code?: string
}
export interface AuthResponse {
  access_token: string
  refresh_token?: string
  media_token?: string
  token_type: string
  user_id: string
  name: string
  role: string
  families: FamilySummary[]
}
export interface UserProfile {
  id: string
  email: string
  name: string
  role: string
  is_active: boolean
  families: FamilySummary[]
}

export const authApi = {
  register: (data: RegisterRequest) => client.post<UserProfile>('/auth/register', data),
  login: (data: LoginRequest) => client.post<AuthResponse>('/auth/login', data),
  refresh: (refresh_token: string) =>
    client.post<{ access_token: string; refresh_token: string; media_token: string; token_type: string }>(
      '/auth/refresh',
      { refresh_token }
    ),
  getMediaToken: () =>
    client.get<{ media_token: string; expires_in: number }>('/auth/media-token'),
  me: () => client.get<UserProfile>('/auth/me'),
}
