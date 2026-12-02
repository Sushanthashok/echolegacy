import client from './client'

export interface StoryComment {
  id: string
  story_id: string
  user_id: string
  author_name: string
  content: string
  created_at: string
}

export interface StoryReport {
  id: string
  story_id: string
  reporter_name?: string
  reason: string
  status: 'open' | 'resolved' | 'dismissed'
  created_at: string
}

export interface TimelineEntry {
  id: string
  type: 'milestone' | 'story'
  year: number
  year_label: string
  title: string
  category: string
  description: string
  story_id: string | null
  people?: { name: string; relationship?: string | null }[]
  places?: string[]
  can_delete: boolean
}

export interface MilestoneCreate {
  year: number
  title: string
  category: string
  description?: string
}

export interface FamilyTreeNode {
  id: string
  family_id: string
  name: string
  relationship_label: string
  generation_level: number
  birth_year?: number | null
  spouse_name?: string | null
  parent_node_id?: string | null
  bio?: string | null
}

export interface FamilyTreeNodeCreate {
  name: string
  relationship_label: string
  generation_level: number
  birth_year?: number | null
  spouse_name?: string | null
  parent_node_id?: string | null
  bio?: string | null
}

export const communityApi = {
  // Comments
  listComments: (storyId: string) =>
    client.get<StoryComment[]>(`/stories/${storyId}/comments`),
  addComment: (storyId: string, content: string) =>
    client.post<StoryComment>(`/stories/${storyId}/comments`, { content }),
  deleteComment: (commentId: string) =>
    client.delete(`/comments/${commentId}`),

  // Reports
  reportStory: (storyId: string, reason: string) =>
    client.post<StoryReport>(`/stories/${storyId}/report`, { reason }),
  resolveReport: (
    reportId: string,
    status: 'resolved' | 'dismissed',
    moderate_action?: 'hide' | 'trash' | null
  ) =>
    client.post<{ id: string; status: string }>(`/reports/${reportId}/resolve`, {
      status,
      moderate_action: moderate_action ?? null,
    }),

  // Timeline & Milestones
  getTimeline: (familyId: string) =>
    client.get<TimelineEntry[]>(`/families/${familyId}/timeline`),
  createMilestone: (familyId: string, data: MilestoneCreate) =>
    client.post<TimelineEntry>(`/families/${familyId}/milestones`, data),
  deleteMilestone: (familyId: string, milestoneId: string) =>
    client.delete(`/families/${familyId}/milestones/${milestoneId}`),

  // Family Tree
  getTree: (familyId: string) =>
    client.get<FamilyTreeNode[]>(`/families/${familyId}/tree`),
  createTreeNode: (familyId: string, data: FamilyTreeNodeCreate) =>
    client.post<FamilyTreeNode>(`/families/${familyId}/tree`, data),
  deleteTreeNode: (familyId: string, nodeId: string) =>
    client.delete(`/families/${familyId}/tree/${nodeId}`),
  importTreeNodes: (familyId: string) =>
    client.post<{ added_count: number }>(`/families/${familyId}/tree/import`),
}
