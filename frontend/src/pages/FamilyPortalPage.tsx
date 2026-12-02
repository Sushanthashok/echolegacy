import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Search, Calendar, MapPin, User,
  BookOpen, X, Plus, Users
} from 'lucide-react'
import { storiesApi, type Story } from '../api/stories'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

const THEMES = [
  'Family & Heritage',
  'Childhood',
  'Work & Calling',
  'Migration & Identity',
  'Traditions & Culture',
  'Nature & Land',
  'Community',
]

const DECADES = ['1940s', '1950s', '1960s', '1970s', '1980s']

export const FamilyPortalPage: React.FC = () => {
  const { families, activeFamilyId } = useAuthStore()
  const activeFamily = families.find(f => f.id === activeFamilyId) || families[0]

  const [stories, setStories] = useState<Story[]>([])
  const [loading, setLoading] = useState(true)

  // Filters
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedTheme, setSelectedTheme] = useState<string | null>(null)
  const [selectedDecade, setSelectedDecade] = useState<string | null>(null)
  const [personFilter, setPersonFilter] = useState('')

  useEffect(() => {
    if (families.length > 0) {
      runSearch()
    } else {
      setStories([])
      setLoading(false)
    }
  }, [selectedTheme, selectedDecade, activeFamilyId, families.length])

  const runSearch = async () => {
    setLoading(true)
    try {
      const res = await storiesApi.search({
        q: searchQuery || undefined,
        theme: selectedTheme || undefined,
        decade: selectedDecade || undefined,
        person: personFilter || undefined,
        limit: 50,
      })
      setStories(res.data)
    } finally {
      setLoading(false)
    }
  }

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    runSearch()
  }

  const clearFilters = () => {
    setSearchQuery('')
    setSelectedTheme(null)
    setSelectedDecade(null)
    setPersonFilter('')
    storiesApi.list(0, 50, true).then(res => setStories(res.data))
  }

  const hasActiveFilters = Boolean(searchQuery || selectedTheme || selectedDecade || personFilter)

  if (families.length === 0) {
    return (
      <div style={{ maxWidth: 680, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Users size={48} style={{ opacity: 0.45 }} />
          <div>
            <h2 style={{ fontSize: 22, marginBottom: 8 }}>Create or Join a Family First</h2>
            <p style={{ fontSize: 14, color: 'var(--color-text-secondary)' }}>
              Each family on EchoLegacy has its own private portal. Create your family archive or enter an invite code from your relatives.
            </p>
          </div>
          <Link to="/families" className="btn btn-primary">
            <Plus size={16} />
            <span>Go to Family Spaces</span>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div style={{ maxWidth: 1040, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Title */}
      <div style={{ textAlign: 'center', marginBottom: 36 }}>
        <span className="eyebrow">EchoLegacy · Family Archive</span>
        <h1 style={{ fontSize: 34, fontWeight: 700, marginBottom: 2 }}>
          {activeFamily ? `${activeFamily.name} Archive` : 'The Family Archive'}
        </h1>
        <WatercolorBrush width={250} centered />
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 16, marginBottom: 16 }}>
          {activeFamily?.description || 'Explore life memories, traditions, and milestones across generations'}
        </p>
        <Link to="/interview" className="btn btn-primary btn-sm">
          <Plus size={15} />
          <span>Contribute a Story</span>
        </Link>
      </div>

      {/* Search Bar */}
      <form onSubmit={handleSearchSubmit} style={{ marginBottom: 24 }}>
        <div style={{ position: 'relative', maxWidth: 640, margin: '0 auto' }}>
          <Search size={18} style={{ position: 'absolute', left: 18, top: 16, color: 'var(--color-amber-400)' }} />
          <input
            id="family-search-input"
            type="text"
            className="input"
            style={{
              paddingLeft: 48,
              paddingRight: 110,
              fontSize: 16,
              height: 52,
              borderRadius: 999,
              background: 'var(--color-surface)',
            }}
            placeholder="Search stories, places, keywords, traditions…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <button
            type="submit"
            className="btn btn-primary btn-sm"
            style={{
              position: 'absolute',
              right: 8,
              top: 8,
              height: 36,
              borderRadius: 999,
            }}
          >
            Search
          </button>
        </div>
      </form>

      {/* Filter Chips */}
      <div style={{
        background: 'var(--color-surface)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-lg)',
        padding: '16px 20px',
        marginBottom: 32,
        display: 'flex',
        flexDirection: 'column',
        gap: 12,
      }}>
        {/* Themes */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 12, color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', minWidth: 60 }}>
            Theme:
          </span>
          {THEMES.map(t => (
            <button
              key={t}
              type="button"
              className={`tag ${selectedTheme === t ? 'tag-amber' : ''}`}
              style={{
                cursor: 'pointer',
                background: selectedTheme === t ? 'var(--color-amber-100)' : 'var(--color-surface-2)',
                border: selectedTheme === t ? '1px solid var(--color-amber-500)' : '1px solid var(--color-border)',
                color: selectedTheme === t ? 'var(--color-amber-600)' : 'var(--color-text-secondary)',
              }}
              onClick={() => setSelectedTheme(selectedTheme === t ? null : t)}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Decades */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 12, color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', minWidth: 60 }}>
            Decade:
          </span>
          {DECADES.map(d => (
            <button
              key={d}
              type="button"
              className={`tag ${selectedDecade === d ? 'tag-green' : ''}`}
              style={{
                cursor: 'pointer',
                background: selectedDecade === d ? '#e6f4ec' : 'var(--color-surface-2)',
                border: selectedDecade === d ? '1px solid var(--color-success)' : '1px solid var(--color-border)',
                color: selectedDecade === d ? 'var(--color-success)' : 'var(--color-text-secondary)',
              }}
              onClick={() => setSelectedDecade(selectedDecade === d ? null : d)}
            >
              <Calendar size={10} />
              {d}
            </button>
          ))}

          {hasActiveFilters && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              style={{ marginLeft: 'auto', padding: '2px 8px', fontSize: 12 }}
              onClick={clearFilters}
            >
              <X size={12} />
              <span>Clear filters</span>
            </button>
          )}
        </div>
      </div>

      {/* Stories Results Grid */}
      {loading ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 280px), 1fr))', gap: 20 }}>
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="glass skeleton" style={{ height: 240 }} />
          ))}
        </div>
      ) : stories.length === 0 ? (
        <div className="glass empty-state">
          <BookOpen size={48} style={{ opacity: 0.3 }} />
          <h3>No oral histories found</h3>
          <p style={{ fontSize: 14 }}>Try adjusting your keywords or clearing the active filters.</p>
          {hasActiveFilters && (
            <button className="btn btn-secondary btn-sm" onClick={clearFilters}>
              Reset Filters
            </button>
          )}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 280px), 1fr))', gap: 20 }}>
          {stories.map(story => (
            <Link
              key={story.id}
              to={`/stories/${story.id}`}
              style={{ textDecoration: 'none', color: 'inherit' }}
            >
              <div
                className="glass"
                style={{
                  padding: 24,
                  height: '100%',
                  display: 'flex',
                  flexDirection: 'column',
                  transition: 'var(--transition)',
                  position: 'relative',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.transform = 'translateY(-2px)'
                  e.currentTarget.style.borderColor = 'var(--color-amber-500)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.transform = 'none'
                  e.currentTarget.style.borderColor = 'var(--color-border)'
                }}
              >
                {/* Header: Title and Era */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, marginBottom: 8 }}>
                  <h3 style={{
                    fontSize: 18,
                    fontFamily: 'var(--font-serif)',
                    color: 'var(--color-text-primary)',
                    lineHeight: 1.3,
                  }}>
                    {story.title || 'Untitled Memory'}
                  </h3>

                  {story.timeline_year && (
                    <span className="tag tag-green" style={{ flexShrink: 0, fontSize: 11 }}>
                      {story.timeline_year}
                    </span>
                  )}
                </div>

                {/* Summary */}
                <p style={{
                  fontSize: 13,
                  color: 'var(--color-text-secondary)',
                  lineHeight: 1.5,
                  marginBottom: 16,
                  display: '-webkit-box',
                  WebkitLineClamp: 3,
                  WebkitBoxOrient: 'vertical',
                  overflow: 'hidden',
                  flex: 1,
                }}>
                  {story.summary || 'Summary generating… click to read full transcript.'}
                </p>

                {/* Tags bottom row */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 'auto' }}>
                  {story.themes?.slice(0, 2).map(t => (
                    <span key={t} className="tag tag-amber" style={{ fontSize: 11 }}>
                      {t}
                    </span>
                  ))}
                  {story.places?.slice(0, 1).map(p => (
                    <span key={p} className="tag" style={{ background: 'var(--color-surface-2)', color: 'var(--color-text-secondary)', fontSize: 11 }}>
                      <MapPin size={9} /> {p}
                    </span>
                  ))}
                  {story.people?.slice(0, 1).map(p => (
                    <span key={p.name} className="tag" style={{ background: 'rgba(139,92,246,0.15)', color: '#a78bfa', fontSize: 11 }}>
                      <User size={9} /> {p.name}
                    </span>
                  ))}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
