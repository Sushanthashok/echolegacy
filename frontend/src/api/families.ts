import client from './client'

export interface FamilySummary {
  id: string
  name: string
  description: string | null
  location: string | null
  invite_code: string | null
  my_role: 'admin' | 'moderator' | 'member' | string
  is_primary_owner: boolean
  member_count: number
  created_at: string | null
}

export interface FamilyMemberInfo {
  id: string
  user_id: string
  name: string
  email: string
  role: string
  is_primary_owner: boolean
  joined_at: string | null
}

export interface InvitationInfo {
  id: string
  invited_email: string | null
  role: string
  token: string
  status: string
  expires_at: string | null
  created_at: string | null
}

export interface InvitePreview {
  family_id: string
  family_name: string
  description: string | null
  role: string
  type: string
}

export interface ModerationLogEntry {
  id: string
  story_id: string | null
  story_title: string | null
  action: string
  actor_name: string
  reason: string | null
  timestamp: string | null
}

export interface ModerationReportEntry {
  id: string
  story_id: string
  reporter_name: string
  reason: string
  status: string
  created_at: string
}

export interface ModerationQueueResponse {
  flagged_stories: any[]
  reports?: ModerationReportEntry[]
  logs: ModerationLogEntry[]
}

export const familiesApi = {
  listMy: () => client.get<FamilySummary[]>('/families/my'),
  create: (data: { name: string; description?: string; location?: string }) =>
    client.post<FamilySummary>('/families', data),
  update: (familyId: string, data: { name?: string; description?: string; location?: string }) =>
    client.patch<FamilySummary>(`/families/${familyId}`, data),
  delete: (familyId: string) => client.delete(`/families/${familyId}`),
  join: (code: string) => client.post<FamilySummary>('/families/join', { code }),
  previewInvite: (code: string) =>
    client.get<InvitePreview>(`/families/invite-preview/${encodeURIComponent(code)}`),
  getMembers: (familyId: string) =>
    client.get<FamilyMemberInfo[]>(`/families/${familyId}/members`),
  updateMemberRole: (familyId: string, userId: string, role: string) =>
    client.patch(`/families/${familyId}/members/${userId}/role`, { role }),
  removeMember: (familyId: string, userId: string) =>
    client.delete(`/families/${familyId}/members/${userId}`),
  transferOwnership: (familyId: string, newOwnerUserId: string) =>
    client.post(`/families/${familyId}/transfer-ownership`, { new_owner_user_id: newOwnerUserId }),
  createInvitation: (familyId: string, data: { invited_email?: string; role?: string }) =>
    client.post<InvitationInfo>(`/families/${familyId}/invitations`, data),
  listInvitations: (familyId: string) =>
    client.get<InvitationInfo[]>(`/families/${familyId}/invitations`),
  revokeInvitation: (familyId: string, invitationId: string) =>
    client.delete(`/families/${familyId}/invitations/${invitationId}`),
  rotateCode: (familyId: string) =>
    client.post<{ invite_code: string }>(`/families/${familyId}/rotate-code`),
  getModerationQueue: (familyId: string) =>
    client.get<ModerationQueueResponse>(`/families/${familyId}/moderation`),
}
