import React, { useEffect, useState } from 'react'
import { Calendar, MapPin, User, Tag, ChevronDown, ChevronUp, Users } from 'lucide-react'
import type { Story } from '../api/stories'
import { storiesApi } from '../api/stories'
import { familiesApi, type FamilyMemberInfo } from '../api/families'
import { useAuthStore } from '../store/authStore'

interface TagEditorProps {
  story: Story
  onUpdate: (updated: Story) => void
}

export const TagEditor: React.FC<TagEditorProps> = ({ story, onUpdate }) => {
  const { user, activeFamilyId } = useAuthStore()
  const isOwner = user?.id === story.storyteller_id || user?.role === 'admin'
  const [expanded, setExpanded] = useState(false)
  const [saving, setSaving] = useState(false)

  // Local editable state
  const [title, setTitle] = useState(story.title || '')
  const [summary, setSummary] = useState(story.summary || '')
  const [keywords, setKeywords] = useState((story.keywords || []).join(', '))
  const [themes, setThemes] = useState((story.themes || []).join(', '))
  const [timelineYear, setTimelineYear] = useState(story.timeline_year || '')
  const [lifeStage, setLifeStage] = useState(story.life_stage || '')
  const [permission, setPermission] = useState(story.permission)
  const [reviewed, setReviewed] = useState(story.enrichment_reviewed)
  const [allowedUserIds, setAllowedUserIds] = useState<string[]>(story.allowed_user_ids || [])
  const [familyMembers, setFamilyMembers] = useState<FamilyMemberInfo[]>([])

  useEffect(() => {
    setTitle(story.title || '')
    setSummary(story.summary || '')
    setKeywords((story.keywords || []).join(', '))
    setThemes((story.themes || []).join(', '))
    setTimelineYear(story.timeline_year || '')
    setLifeStage(story.life_stage || '')
    setPermission(story.permission)
    setReviewed(story.enrichment_reviewed)
    setAllowedUserIds(story.allowed_user_ids || [])
  }, [story])

  const targetFamilyId = story.family_id || activeFamilyId
  useEffect(() => {
    if (expanded && isOwner && targetFamilyId && permission === 'selected_family') {
      familiesApi.getMembers(targetFamilyId)
        .then(res => setFamilyMembers(res.data.filter(m => m.user_id !== story.storyteller_id)))
        .catch(() => {})
    }
  }, [expanded, isOwner, targetFamilyId, permission, story.storyteller_id])

  const toggleAllowedUser = (uid: string) => {
    setAllowedUserIds(prev => (prev.includes(uid) ? prev.filter(id => id !== uid) : [...prev, uid]))
  }

  const save = async () => {
    setSaving(true)
    try {
      const res = await storiesApi.update(story.id, {
        title: title || undefined,
        summary: summary || undefined,
        keywords: keywords.split(',').map(k => k.trim()).filter(Boolean),
        themes: themes.split(',').map(t => t.trim()).filter(Boolean),
        timeline_year: timelineYear || undefined,
        life_stage: lifeStage || null,
        permission,
        enrichment_reviewed: reviewed,
        allowed_user_ids: permission === 'selected_family' ? allowedUserIds : undefined,
      })
      onUpdate(res.data)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="glass" style={{ padding: 20 }}>
      <button
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          width: '100%',
          background: 'none',
          border: 'none',
          cursor: 'pointer',
          color: 'var(--color-text-primary)',
          fontSize: 15,
          fontWeight: 600,
          padding: 0,
        }}
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
      >
        <Tag size={16} style={{ color: 'var(--color-amber-400)' }} />
        Story Tags & Metadata
        <div style={{ marginLeft: 'auto' }}>
          {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </div>
      </button>

      {/* Tag display (always visible) */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 12 }}>
        {story.themes?.map(t => (
          <span key={t} className="tag tag-amber">{t}</span>
        ))}
        {story.keywords?.slice(0, 5).map(k => (
          <span key={k} className="tag tag-blue">{k}</span>
        ))}
        {story.timeline_year && (
          <span className="tag tag-green">
            <Calendar size={10} />
            {story.timeline_year}
          </span>
        )}
        {story.places?.map(p => (
          <span key={p} className="tag tag-green">
            <MapPin size={10} />
            {p}
          </span>
        ))}
        {story.people?.map(p => (
          <span key={p.name} className="tag" style={{ background: 'rgba(139,92,246,0.15)', color: '#a78bfa', border: '1px solid rgba(139,92,246,0.2)' }}>
            <User size={10} />
            {p.name} ({p.relationship})
          </span>
        ))}
      </div>

      {/* Editable section */}
      {expanded && isOwner && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 16 }}>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Title</label>
            <input className="input" value={title} onChange={e => setTitle(e.target.value)} placeholder="Story title…" />
          </div>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Summary</label>
            <textarea className="input" value={summary} onChange={e => setSummary(e.target.value)} rows={3} placeholder="A short summary…" style={{ resize: 'vertical' }} />
          </div>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Keywords (comma-separated)</label>
            <input className="input" value={keywords} onChange={e => setKeywords(e.target.value)} placeholder="memory, family, village" />
          </div>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Themes (comma-separated)</label>
            <input className="input" value={themes} onChange={e => setThemes(e.target.value)} placeholder="Family & Heritage, Resilience" />
          </div>
          <div style={{ display: 'flex', gap: 12 }}>
            <div style={{ flex: 1 }}>
              <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Approximate Year/Decade</label>
              <input className="input" value={timelineYear} onChange={e => setTimelineYear(e.target.value)} placeholder="1960s" />
            </div>
            <div style={{ flex: 1 }}>
              <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Visibility</label>
              <select className="input" value={permission} onChange={e => setPermission(e.target.value)}>
                <option value="private">Private (only me)</option>
                <option value="selected_family">Selected family</option>
                <option value="all_family">All family</option>
              </select>
            </div>
          </div>

          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'block', marginBottom: 4 }}>Memory Category / Life Stage</label>
            <select className="input" value={lifeStage} onChange={e => setLifeStage(e.target.value)}>
              <option value="">Uncategorized</option>
              <option value="Childhood">Childhood</option>
              <option value="Education">Education</option>
              <option value="Marriage">Marriage</option>
              <option value="Career">Career</option>
              <option value="Travel">Travel</option>
              <option value="Milestone">Milestone</option>
              <option value="Other">Other</option>
            </select>
          </div>

          {permission === 'selected_family' && (
            <div style={{ padding: 12, borderRadius: 'var(--radius-sm)', background: 'var(--color-surface-2)', border: '1px solid var(--color-border)' }}>
              <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', fontWeight: 600, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                <Users size={13} color="var(--color-amber-400)" />
                Choose which relatives can view this story:
              </div>
              {familyMembers.length === 0 ? (
                <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>No other relatives have joined this family yet.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {familyMembers.map(m => (
                    <label key={m.user_id} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={allowedUserIds.includes(m.user_id)}
                        onChange={() => toggleAllowedUser(m.user_id)}
                        style={{ accentColor: 'var(--color-amber-500)' }}
                      />
                      <span>{m.name}</span>
                      <span style={{ fontSize: 11, color: 'var(--color-text-muted)' }}>({m.role})</span>
                    </label>
                  ))}
                </div>
              )}
            </div>
          )}

          <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', fontSize: 14 }}>
            <input
              type="checkbox"
              checked={reviewed}
              onChange={e => setReviewed(e.target.checked)}
              style={{ accentColor: 'var(--color-amber-500)' }}
            />
            <span style={{ color: 'var(--color-text-secondary)' }}>I've reviewed and approved these tags</span>
          </label>

          <button className="btn btn-primary btn-sm" onClick={save} disabled={saving} style={{ alignSelf: 'flex-start' }}>
            {saving ? 'Saving…' : 'Save Changes'}
          </button>
        </div>
      )}
    </div>
  )
}
