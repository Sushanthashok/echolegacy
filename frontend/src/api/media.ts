import client, { API_BASE_URL } from './client'

export interface MediaItem {
  id: string
  family_id: string
  story_id: string | null
  uploaded_by: string
  uploader_name: string
  media_type: 'photo' | 'video' | string
  title: string | null
  caption: string | null
  mime_type: string
  file_size: number
  created_at: string | null
}

export interface NotificationItem {
  id: string
  family_id: string | null
  story_id: string | null
  message: string
  read_status: boolean
  created_at: string | null
}

export const mediaApi = {
  list: (familyId: string, storyId?: string, skip = 0, limit = 50) =>
    client.get<MediaItem[]>(`/families/${familyId}/media`, {
      params: { ...(storyId ? { story_id: storyId } : {}), skip, limit },
    }),
  upload: (familyId: string, file: File, opts?: { story_id?: string; title?: string; caption?: string }) => {
    const form = new FormData()
    form.append('file', file)
    if (opts?.story_id) form.append('story_id', opts.story_id)
    if (opts?.title) form.append('title', opts.title)
    if (opts?.caption) form.append('caption', opts.caption)
    return client.post<MediaItem>(`/families/${familyId}/media`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    })
  },
  delete: (mediaId: string) => client.delete(`/media/${mediaId}`),
  fileUrl: (mediaId: string, token: string | null) =>
    `${API_BASE_URL}/media/${mediaId}/file?token=${encodeURIComponent(token || '')}`,
}

export const notificationsApi = {
  list: () => client.get<{ unread_count: number; items: NotificationItem[] }>('/notifications'),
  markRead: (id: string) => client.post(`/notifications/${id}/read`),
  markAllRead: () => client.post('/notifications/read-all'),
}
