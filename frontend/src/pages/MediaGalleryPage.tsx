import React, { useEffect, useState } from 'react'
import { Image, Video, Upload, Trash2, Users, Plus, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { mediaApi, type MediaItem } from '../api/media'
import { authApi } from '../api/auth'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

export const MediaGalleryPage: React.FC = () => {
  const { user, families, activeFamilyId, mediaToken, setMediaToken } = useAuthStore()
  const activeFamily = families.find(f => f.id === activeFamilyId) || families[0]

  const [items, setItems] = useState<MediaItem[]>([])
  const [loading, setLoading] = useState(true)
  const [hasMore, setHasMore] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [filter, setFilter] = useState<'all' | 'photo' | 'video'>('all')
  const [previewItem, setPreviewItem] = useState<MediaItem | null>(null)

  // Upload state
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [caption, setCaption] = useState('')
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const refreshMedia = () => {
      authApi.getMediaToken().then(res => setMediaToken(res.data.media_token)).catch(() => {})
    }
    refreshMedia()
    const timer = setInterval(refreshMedia, 90000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (activeFamily) {
      loadMedia(activeFamily.id)
    } else {
      setItems([])
      setLoading(false)
    }
  }, [activeFamily?.id])

  const loadMedia = async (famId: string) => {
    setLoading(true)
    try {
      const res = await mediaApi.list(famId, undefined, 0, 50)
      setItems(res.data)
      setHasMore(res.data.length === 50)
    } finally {
      setLoading(false)
    }
  }

  const handleLoadMore = async () => {
    if (!activeFamily || loadingMore) return
    setLoadingMore(true)
    try {
      const res = await mediaApi.list(activeFamily.id, undefined, items.length, 50)
      setItems(prev => {
        const existingIds = new Set(prev.map(i => i.id))
        return [...prev, ...res.data.filter(i => !existingIds.has(i.id))]
      })
      setHasMore(res.data.length === 50)
    } finally {
      setLoadingMore(false)
    }
  }

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeFamily || !file) return
    setUploading(true)
    setError(null)
    try {
      const res = await mediaApi.upload(activeFamily.id, file, {
        title: title.trim() || undefined,
        caption: caption.trim() || undefined,
      })
      setItems([res.data, ...items])
      setFile(null)
      setTitle('')
      setCaption('')
      const input = document.getElementById('media-file-input') as HTMLInputElement | null
      if (input) input.value = ''
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Upload failed. Check file format and size (max 50MB).')
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (mediaId: string) => {
    try {
      await mediaApi.delete(mediaId)
      setItems(prev => prev.filter(i => i.id !== mediaId))
      if (previewItem?.id === mediaId) setPreviewItem(null)
    } catch {
      alert('Could not delete media item.')
    }
  }

  if (!activeFamily) {
    return (
      <div style={{ maxWidth: 680, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Users size={48} style={{ opacity: 0.45 }} />
          <div>
            <h2 style={{ fontSize: 22, marginBottom: 8 }}>Join or Create a Family First</h2>
            <p style={{ fontSize: 14, color: 'var(--color-text-secondary)' }}>
              Photos and videos are privately shared inside each family space.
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

  const filtered = items.filter(i => filter === 'all' || i.media_type === filter)
  const canModerate = activeFamily.my_role === 'admin' || activeFamily.my_role === 'moderator'

  return (
    <div style={{ maxWidth: 1040, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      <div style={{ marginBottom: 28 }}>
        <span className="eyebrow">EchoLegacy · Album</span>
        <h1 style={{ fontSize: 34, fontWeight: 700, marginBottom: 2 }}>{activeFamily.name} — Photos & Videos</h1>
        <WatercolorBrush width={250} />
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 15 }}>
          Preserve cherished family photographs and video clips exclusively for {activeFamily.name} members.
        </p>
      </div>

      {/* Upload Card */}
      <div className="glass" style={{ padding: 24, marginBottom: 28 }}>
        <h2 style={{ fontSize: 17, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
          <Upload size={16} color="var(--color-amber-400)" />
          Share a Photo or Video Memory
        </h2>
        {error && (
          <div style={{ color: '#ef4444', fontSize: 13, marginBottom: 12 }}>{error}</div>
        )}
        <form onSubmit={handleUpload} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 220px), 1fr))', gap: 12, alignItems: 'end' }}>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>Photo or Video *</label>
            <input
              id="media-file-input"
              type="file"
              accept="image/*,video/*"
              className="input"
              style={{ padding: 8 }}
              onChange={e => setFile(e.target.files?.[0] || null)}
              required
            />
          </div>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>Title</label>
            <input
              className="input"
              placeholder="e.g. Diwali 1998 at Grandparents' House"
              value={title}
              onChange={e => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label style={{ fontSize: 12, color: 'var(--color-text-secondary)', display: 'block', marginBottom: 4 }}>Caption (optional)</label>
            <input
              className="input"
              placeholder="Who is in this memory?"
              value={caption}
              onChange={e => setCaption(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={uploading || !file}>
            <Upload size={15} />
            <span>{uploading ? 'Uploading…' : 'Upload Memory'}</span>
          </button>
        </form>
      </div>

      {/* Filter Pills */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20 }}>
        {(['all', 'photo', 'video'] as const).map(f => (
          <button
            key={f}
            className={`btn btn-sm ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setFilter(f)}
          >
            {f === 'all' ? `All (${items.length})` : f === 'photo' ? `Photos (${items.filter(x => x.media_type === 'photo').length})` : `Videos (${items.filter(x => x.media_type === 'video').length})`}
          </button>
        ))}
      </div>

      {/* Gallery Grid */}
      {loading ? (
        <div className="glass skeleton" style={{ height: 220 }} />
      ) : filtered.length === 0 ? (
        <div className="glass empty-state" style={{ padding: 48 }}>
          <Image size={44} style={{ opacity: 0.4 }} />
          <p style={{ color: 'var(--color-text-secondary)' }}>No photos or videos shared in {activeFamily.name} yet.</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 240px), 1fr))', gap: 18 }}>
          {filtered.map(item => {
            const url = mediaApi.fileUrl(item.id, mediaToken)
            const canDelete = item.uploaded_by === user?.id || canModerate || user?.role === 'admin'
            return (
              <div key={item.id} className="glass" style={{ overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                <div
                  style={{ height: 190, background: 'var(--color-surface-2)', cursor: 'pointer', position: 'relative', overflow: 'hidden' }}
                  onClick={() => setPreviewItem(item)}
                >
                  {item.media_type === 'photo' ? (
                    <img
                      src={url}
                      alt={item.title || 'Family photo'}
                      loading="lazy"
                      decoding="async"
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    />
                  ) : (
                    <video
                      src={url}
                      preload="metadata"
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                      muted
                    />
                  )}
                  <span className="tag tag-amber" style={{ position: 'absolute', top: 10, left: 10, fontSize: 11 }}>
                    {item.media_type === 'photo' ? <Image size={11} /> : <Video size={11} />}
                    {item.media_type}
                  </span>
                </div>

                <div style={{ padding: 14, flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 8 }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 15, marginBottom: 4 }}>{item.title}</div>
                    {item.caption && <div style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>{item.caption}</div>}
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11, color: 'var(--color-text-muted)', paddingTop: 6, borderTop: '1px solid var(--color-border)' }}>
                    <span>By {item.uploader_name}</span>
                    {canDelete && (
                      <button className="btn btn-ghost btn-sm" onClick={() => handleDelete(item.id)} title="Delete media">
                        <Trash2 size={13} color="#ef4444" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {!loading && hasMore && (
        <div style={{ display: 'flex', justifyContent: 'center', marginTop: 20 }}>
          <button
            className="btn btn-secondary"
            onClick={handleLoadMore}
            disabled={loadingMore}
          >
            {loadingMore ? 'Loading...' : 'Load More Memories'}
          </button>
        </div>
      )}

      {/* Lightbox Modal */}
      {previewItem && (
        <div className="modal-backdrop" onClick={() => setPreviewItem(null)}>
          <div className="modal" style={{ maxWidth: 760, width: '95%' }} onClick={e => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h3 style={{ fontSize: 18 }}>{previewItem.title}</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setPreviewItem(null)}><X size={16} /></button>
            </div>
            {previewItem.media_type === 'photo' ? (
              <img
                src={mediaApi.fileUrl(previewItem.id, mediaToken)}
                alt={previewItem.title || ''}
                style={{ width: '100%', maxHeight: '65vh', objectFit: 'contain', borderRadius: 8 }}
              />
            ) : (
              <video
                src={mediaApi.fileUrl(previewItem.id, mediaToken)}
                controls
                autoPlay
                style={{ width: '100%', maxHeight: '65vh', borderRadius: 8 }}
              />
            )}
            {previewItem.caption && (
              <p style={{ marginTop: 12, fontSize: 14, color: 'var(--color-text-secondary)' }}>{previewItem.caption}</p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
