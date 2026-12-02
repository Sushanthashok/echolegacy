import client from './client'

export interface SessionCreate { life_stage?: string; permission?: string }
export interface Session {
  id: string; story_id: string; status: string
  current_question: string | null; life_stage: string | null
  consent_recorded: boolean; answer_count: number
}
export interface ConsentResponse { session_id: string; status: string; first_question: string }
export interface AnswerResponse { answer_id: string; transcript: string; next_question: string | null; session_status: string }

export const sessionsApi = {
  create: (data: SessionCreate) => client.post<Session>('/sessions', data),
  get: (id: string) => client.get<Session>(`/sessions/${id}`),
  consent: (id: string) => client.post<ConsentResponse>(`/sessions/${id}/consent`),
  answer: (id: string, question: string, audioBlob: Blob) => {
    const form = new FormData()
    form.append('audio', audioBlob, 'recording.webm')
    form.append('question', question)
    return client.post<AnswerResponse>(`/sessions/${id}/answer`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    })
  },
  skip: (id: string) => client.post<{ skipped: boolean; next_question: string }>(`/sessions/${id}/skip`),
  complete: (id: string) => client.post<{ status: string; story_id: string }>(`/sessions/${id}/complete`),
}
