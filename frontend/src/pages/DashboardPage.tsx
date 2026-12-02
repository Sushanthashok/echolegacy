import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Mic, BookOpen, Clock, Calendar, ArrowRight, Plus, Trash2 } from 'lucide-react'
import { storiesApi, type Story } from '../api/stories'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

export const DashboardPage: React.FC = () => {
  const { user, families, activeFamilyId } = useAuthStore()
  const activeFamily = families.find(f => f.id === activeFamilyId) || families[0]
  const [stories, setStories] = useState<Story[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadStories()
  }, [activeFamilyId])

  const loadStories = async () => {
    try {
      const res = await storiesApi.list(0, 50)
      setStories(res.data)
    } finally {
      setLoading(false)
    }
  }

  const handleMoveToTrash = async (storyId: string) => {
    try {
      const res = await storiesApi.moderate(storyId, 'trash', 'Moved to trash by author')
      setStories(prev => prev.map(s => (s.id === storyId ? res.data : s)))
    } catch {
      alert('Could not move story to trash.')
    }
  }

  return (
    <div style={{ maxWidth: 960, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 32,
        flexWrap: 'wrap',
        gap: 16,
      }}>
        <div>
          <span className="eyebrow">EchoLegacy · My Stories</span>
          <h1 style={{ fontSize: 32, fontWeight: 700, marginBottom: 2 }}>
            My Oral Histories {activeFamily ? `— ${activeFamily.name}` : ''}
          </h1>
          <WatercolorBrush width={240} />
          <p style={{ color: 'var(--color-text-secondary)', fontSize: 15 }}>
            Welcome back, {user?.name}. Here are the memories and stories you've preserved{activeFamily ? ` in ${activeFamily.name}` : ''}.
          </p>
        </div>

        <Link to="/interview" className="btn btn-primary" id="btn-new-story">
          <Plus size={18} />
          <span>New Story Session</span>
        </Link>
      </div>

      {/* Stories list */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {[1, 2, 3].map(i => (
            <div key={i} className="glass skeleton" style={{ height: 110 }} />
          ))}
        </div>
      ) : stories.length === 0 ? (
        <div className="glass empty-state">
          <BookOpen size={48} style={{ opacity: 0.4 }} />
          <div>
            <h3 style={{ fontSize: 18, marginBottom: 6 }}>No stories recorded yet</h3>
            <p style={{ fontSize: 14 }}>Start your very first session to preserve a memory for your family.</p>
          </div>
          <Link to="/interview" className="btn btn-primary">
            <Mic size={16} />
            <span>Begin First Recording</span>
          </Link>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {stories.map(story => (
            <div
              key={story.id}
              className="glass"
              style={{
                padding: 24,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start',
                gap: 20,
              }}
            >
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8, flexWrap: 'wrap' }}>
                  <h2 style={{ fontSize: 20, fontFamily: 'var(--font-serif)', color: 'var(--color-text-primary)' }}>
                    {story.title || 'Untitled Memory'}
                  </h2>

                  <span className={`tag ${
                    story.permission === 'all_family' ? 'tag-green' :
                    story.permission === 'selected_family' ? 'tag-blue' : 'tag-amber'
                  }`}>
                    {story.permission === 'all_family' ? 'All Family' :
                     story.permission === 'selected_family' ? 'Selected Family' : 'Private'}
                  </span>

                  {story.moderation_status && story.moderation_status !== 'active' && (
                    <span className="tag" style={{ background: 'rgba(239,68,68,0.15)', color: '#ef4444', border: '1px solid rgba(239,68,68,0.3)' }}>
                      {story.moderation_status === 'hidden' ? 'Hidden' :
                       story.moderation_status === 'trashed' ? 'In Trash' : 'Review Requested'}
                    </span>
                  )}

                  {story.timeline_year && (
                    <span className="tag" style={{ background: 'var(--color-surface-2)', color: 'var(--color-text-secondary)' }}>
                      <Calendar size={11} /> {story.timeline_year}
                    </span>
                  )}
                </div>

                <p style={{
                  fontSize: 14,
                  color: 'var(--color-text-secondary)',
                  lineHeight: 1.5,
                  marginBottom: 12,
                  display: '-webkit-box',
                  WebkitLineClamp: 2,
                  WebkitBoxOrient: 'vertical',
                  overflow: 'hidden',
                }}>
                  {story.summary || 'Summary generating… click to view transcript and metadata.'}
                </p>

                {/* Theme tags */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                  {story.themes?.map(theme => (
                    <span key={theme} className="tag tag-amber" style={{ fontSize: 11 }}>
                      {theme}
                    </span>
                  ))}
                  {story.keywords?.slice(0, 3).map(kw => (
                    <span key={kw} className="tag tag-blue" style={{ fontSize: 11 }}>
                      {kw}
                    </span>
                  ))}
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 10 }}>
                <div style={{ display: 'flex', gap: 8 }}>
                  {story.moderation_status !== 'trashed' && (
                    <button
                      className="btn btn-ghost btn-sm"
                      onClick={() => handleMoveToTrash(story.id)}
                      title="Move to recoverable trash"
                    >
                      <Trash2 size={14} color="#ef4444" />
                    </button>
                  )}
                  <Link
                    to={`/stories/${story.id}`}
                    className="btn btn-secondary btn-sm"
                    title="Listen, edit transcript, and update tags"
                  >
                    <span>Open Story</span>
                    <ArrowRight size={14} />
                  </Link>
                </div>

                {story.duration_seconds && (
                  <span style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'flex', alignItems: 'center', gap: 4 }}>
                    <Clock size={12} />
                    {Math.round(story.duration_seconds)}s
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
