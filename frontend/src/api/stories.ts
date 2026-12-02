import client, { API_BASE_URL } from './client'

export interface Segment {
  id: string
  index?: number
  segment_index?: number
  start_sec: number
  end_sec: number
  text: string
  edited_text?: string | null
}
export interface Story {
  id: string
  title: string | null
  summary: string | null
  full_transcript?: string | null
  audio_path?: string | null
  keywords: string[]
  themes: string[]
  people: { name: string; relationship: string }[]
  places: string[]
  timeline_year: string | null
  timeline_confidence: string | null
  life_stage?: string | null
  permission: string
  status: string
  enrichment_reviewed: boolean
  storyteller_id: string
  family_id?: string | null
  moderation_status?: 'active' | 'hidden' | 'trashed' | 'review_requested' | string
  moderation_reason?: string | null
  deleted_at?: string | null
  allowed_user_ids?: string[]
  duration_seconds: number | null
  created_at: string | null
  segments: Segment[]
}
export interface StoryUpdate {
  title?: string; summary?: string; keywords?: string[]; themes?: string[]
  people?: { name: string; relationship: string }[]; places?: string[]
  timeline_year?: string; life_stage?: string | null; permission?: string; enrichment_reviewed?: boolean
  allowed_user_ids?: string[]
}
export interface SearchParams { q?: string; person?: string; theme?: string; decade?: string; limit?: number }

export const storiesApi = {
  list: (skip = 0, limit = 50, portal = false) =>
    client.get<Story[]>('/stories', { params: { skip, limit, portal } }),
  search: (params: SearchParams) => client.get<Story[]>('/stories/search', { params }),
  get: (id: string) => client.get<Story>(`/stories/${id}`),
  update: (id: string, data: StoryUpdate) => client.patch<Story>(`/stories/${id}`, data),
  delete: (id: string) => client.delete(`/stories/${id}`),
  moderate: (id: string, action: 'hide' | 'trash' | 'restore' | 'request_review', reason?: string) =>
    client.post<Story>(`/stories/${id}/moderate`, { action, reason }),
  editSegments: (id: string, edits: { index: number; text: string }[]) =>
    client.patch<Segment[]>(`/stories/${id}/segments`, edits),
  enrich: (id: string) => client.post<Story>(`/stories/${id}/enrich`),
  exportUrl: (id: string) => `${API_BASE_URL}/stories/${id}/export`,
  exportZip: (id: string) => client.get<Blob>(`/stories/${id}/export`, { responseType: 'blob' }),
}
