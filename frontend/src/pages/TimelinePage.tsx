import React, { useEffect, useState } from 'react'
import { Calendar, Plus, Trash2, BookOpen, Flag, Users, MapPin, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { communityApi, type TimelineEntry } from '../api/community'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

const CATEGORIES = [
  'All',
  'Childhood',
  'Education',
  'Marriage',
  'Career',
  'Travel',
  'Milestone',
  'Birth',
  'Achievement',
  'Other',
]

export const TimelinePage: React.FC = () => {
  const { families, activeFamilyId } = useAuthStore()
  const activeFamily = families.find((f) => f.id === activeFamilyId) || families[0]

  const [entries, setEntries] = useState<TimelineEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [showAddForm, setShowAddForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [year, setYear] = useState<string>(String(new Date().getFullYear()))
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('Milestone')
  const [description, setDescription] = useState('')

  useEffect(() => {
    if (activeFamily) {
      loadTimeline(activeFamily.id)
    } else {
      setEntries([])
      setLoading(false)
    }
  }, [activeFamily?.id])

  const loadTimeline = async (familyId: string) => {
    setLoading(true)
    setError(null)
    try {
      const res = await communityApi.getTimeline(familyId)
      setEntries(res.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not load family timeline.')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateMilestone = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeFamily || !title.trim()) return
    const parsedYear = parseInt(year, 10)
    if (Number.isNaN(parsedYear) || parsedYear < 1000 || parsedYear > 2100) {
      setError('Please enter a valid 4-digit year (e.g. 1975).')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await communityApi.createMilestone(activeFamily.id, {
        year: parsedYear,
        title: title.trim(),
        category,
        description: description.trim(),
      })
      setTitle('')
      setDescription('')
      setShowAddForm(false)
      await loadTimeline(activeFamily.id)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not add milestone.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDeleteMilestone = async (milestoneId: string) => {
    if (!activeFamily) return
    try {
      await communityApi.deleteMilestone(activeFamily.id, milestoneId)
      setEntries((prev) => prev.filter((item) => item.id !== milestoneId))
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Could not delete milestone.')
    }
  }

  if (!activeFamily) {
    return (
      <div style={{ maxWidth: 680, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Users size={48} style={{ opacity: 0.45 }} />
          <div>
            <p style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              Join or Create a Family First
            </p>
            <p style={{ fontSize: '0.9rem', marginTop: 6 }}>
              Your family timeline brings together stories and historical milestones across generations.
            </p>
          </div>
          <Link to="/families" className="btn btn-primary" style={{ textDecoration: 'none' }}>
            Go to Family Management
          </Link>
        </div>
      </div>
    )
  }

  const filteredEntries =
    categoryFilter === 'All'
      ? entries
      : entries.filter((e) => (e.category || '').toLowerCase() === categoryFilter.toLowerCase())

  return (
    <div style={{ maxWidth: 960, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          flexWrap: 'wrap',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <div>
          <span className="eyebrow">EchoLegacy · Chronology</span>
          <h1 style={{ fontSize: '2rem', fontWeight: 700, marginBottom: 2, display: 'flex', alignItems: 'center', gap: 10 }}>
            <Calendar size={26} color="var(--color-amber-400)" />
            {activeFamily.name} Timeline
          </h1>
          <WatercolorBrush width={240} />
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.92rem' }}>
            Chronological journey of {activeFamily.name} memories, oral histories, and key milestones.
          </p>
        </div>

        <button
          className="btn btn-primary"
          onClick={() => setShowAddForm((prev) => !prev)}
        >
          {showAddForm ? <X size={16} /> : <Plus size={16} />}
          {showAddForm ? 'Close Form' : 'Add Milestone'}
        </button>
      </div>

      {error && (
        <div
          style={{
            marginBottom: 18,
            padding: '10px 14px',
            borderRadius: 10,
            background: 'rgba(201, 59, 59, 0.08)',
            border: '1px solid rgba(201, 59, 59, 0.3)',
            color: '#b92b2b',
            fontSize: '0.88rem',
          }}
        >
          {error}
        </div>
      )}

      {/* Add Milestone Form */}
      {showAddForm && (
        <form
          onSubmit={handleCreateMilestone}
          className="glass"
          style={{ padding: 22, marginBottom: 26, border: '1px solid rgba(77, 100, 61, 0.28)' }}
        >
          <h3 style={{ fontSize: '1.05rem', marginBottom: 14, color: 'var(--color-amber-400)' }}>
            Add Family Milestone
          </h3>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: 12,
              marginBottom: 12,
            }}
          >
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Year *
              </label>
              <input
                type="number"
                className="input"
                value={year}
                onChange={(e) => setYear(e.target.value)}
                min={1000}
                max={2100}
                required
                placeholder="e.g. 1975"
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Category
              </label>
              <select
                className="input"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                {CATEGORIES.filter((c) => c !== 'All').map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div style={{ gridColumn: '1 / -1' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Milestone Title *
              </label>
              <input
                type="text"
                className="input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                placeholder="e.g. Grandfather's Wedding in Kochi"
              />
            </div>

            <div style={{ gridColumn: '1 / -1' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--color-text-secondary)', marginBottom: 4 }}>
                Description
              </label>
              <textarea
                className="input"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief details about this event..."
              />
            </div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setShowAddForm(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Milestone'}
            </button>
          </div>
        </form>
      )}

      {/* Category Filters */}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 28 }}>
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            onClick={() => setCategoryFilter(cat)}
            className={categoryFilter === cat ? 'btn btn-primary' : 'btn btn-secondary'}
            style={{ padding: '6px 12px', fontSize: '0.82rem' }}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Timeline Content */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {[1, 2, 3].map((n) => (
            <div key={n} className="glass skeleton" style={{ height: 110, borderRadius: 16 }} />
          ))}
        </div>
      ) : filteredEntries.length === 0 ? (
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Calendar size={44} style={{ opacity: 0.4 }} />
          <div>
            <p style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              No timeline entries found
            </p>
            <p style={{ fontSize: '0.88rem', marginTop: 4 }}>
              Record family stories with dates or add key family milestones to build your chronological archive.
            </p>
          </div>
        </div>
      ) : (
        <div style={{ position: 'relative', paddingLeft: 32 }}>
          {/* Vertical Spine */}
          <div
            style={{
              position: 'absolute',
              left: 11,
              top: 12,
              bottom: 12,
              width: 2,
              background: 'linear-gradient(180deg, var(--color-amber-500), rgba(77, 100, 61, 0.18))',
            }}
          />

          <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
            {filteredEntries.map((entry) => {
              const isStory = entry.type === 'story'
              return (
                <div key={`${entry.type}-${entry.id}`} style={{ position: 'relative' }}>
                  {/* Spine Node Dot */}
                  <div
                    style={{
                      position: 'absolute',
                      left: -28,
                      top: 18,
                      width: 16,
                      height: 16,
                      borderRadius: '50%',
                      background: isStory ? 'var(--color-amber-500)' : 'var(--color-sepia)',
                      border: '3px solid #ffffff',
                      boxShadow: isStory
                        ? '0 0 0 2px rgba(77, 100, 61, 0.25)'
                        : '0 0 0 2px rgba(140, 115, 75, 0.25)',
                    }}
                  />

                  <div className="glass" style={{ padding: 20 }}>
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'flex-start',
                        gap: 12,
                        marginBottom: 8,
                        flexWrap: 'wrap',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                        <span
                          style={{
                            fontSize: '1.05rem',
                            fontWeight: 700,
                            color: isStory ? 'var(--color-amber-600)' : '#6e5838',
                            background: isStory
                              ? 'var(--color-amber-100)'
                              : 'rgba(140, 115, 75, 0.14)',
                            padding: '3px 10px',
                            borderRadius: 999,
                          }}
                        >
                          {entry.year_label}
                        </span>
                        <span
                          style={{
                            fontSize: '0.75rem',
                            textTransform: 'uppercase',
                            letterSpacing: '0.05em',
                            color: 'var(--color-text-secondary)',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: 4,
                          }}
                        >
                          {isStory ? <BookOpen size={13} /> : <Flag size={13} />}
                          {isStory ? 'Family Story' : 'Milestone'} · {entry.category}
                        </span>
                      </div>

                      {entry.can_delete && entry.type === 'milestone' && (
                        <button
                          className="btn btn-ghost"
                          onClick={() => handleDeleteMilestone(entry.id)}
                          title="Delete milestone"
                          style={{ padding: '4px 8px', color: '#b92b2b' }}
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </div>

                    <h3 style={{ fontSize: '1.15rem', marginBottom: 6 }}>
                      {isStory && entry.story_id ? (
                        <Link
                          to={`/stories/${entry.story_id}`}
                          style={{ color: 'var(--color-text-primary)', textDecoration: 'none' }}
                        >
                          {entry.title}
                        </Link>
                      ) : (
                        entry.title
                      )}
                    </h3>

                    {entry.description && (
                      <p
                        style={{
                          fontSize: '0.9rem',
                          color: 'var(--color-text-secondary)',
                          lineHeight: 1.55,
                          marginBottom: 10,
                        }}
                      >
                        {entry.description}
                      </p>
                    )}

                    {((entry.people && entry.people.length > 0) ||
                      (entry.places && entry.places.length > 0) ||
                      (isStory && entry.story_id)) && (
                      <div
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          flexWrap: 'wrap',
                          gap: 10,
                          marginTop: 10,
                          paddingTop: 10,
                          borderTop: '1px solid var(--color-border)',
                        }}
                      >
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          {entry.people?.map((p, idx) => (
                            <span key={idx} className="tag">
                              {p.name}
                            </span>
                          ))}
                          {entry.places?.map((pl, idx) => (
                            <span
                              key={idx}
                              className="tag"
                              style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}
                            >
                              <MapPin size={11} /> {pl}
                            </span>
                          ))}
                        </div>

                        {isStory && entry.story_id && (
                          <Link
                            to={`/stories/${entry.story_id}`}
                            style={{
                              fontSize: '0.84rem',
                              color: 'var(--color-amber-400)',
                              textDecoration: 'none',
                              fontWeight: 500,
                            }}
                          >
                            Listen & Read Story →
                          </Link>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
