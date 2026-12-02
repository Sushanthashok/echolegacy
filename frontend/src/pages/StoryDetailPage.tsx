import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Download, Trash2, Sparkles, Edit3, Save,
  ArrowLeft, AlertTriangle, Volume2, RotateCcw, Send, Image, Upload, Flag, MessageSquare
} from 'lucide-react'
import { storiesApi, type Story } from '../api/stories'
import { API_BASE_URL } from '../api/client'
import { authApi } from '../api/auth'
import { mediaApi, type MediaItem } from '../api/media'
import { communityApi, type StoryComment } from '../api/community'
import { AudioPlayer } from '../components/AudioPlayer'
import { TagEditor } from '../components/TagEditor'
import { useAuthStore } from '../store/authStore'

export const StoryDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user, mediaToken, setMediaToken, families, activeFamilyId } = useAuthStore()

  const [story, setStory] = useState<Story | null>(null)
  const [storyMedia, setStoryMedia] = useState<MediaItem[]>([])
  const [loading, setLoading] = useState(true)
  const [enriching, setEnriching] = useState(false)
  const [editingSegmentIdx, setEditingSegmentIdx] = useState<number | null>(null)
  const [editText, setEditText] = useState('')
  const [savingSegment, setSavingSegment] = useState(false)
  const [deleteConfirm, setDeleteConfirm] = useState(false)

  // Moderation & Media state
  const [moderateModal, setModerateModal] = useState<'hide' | 'trash' | 'request_review' | null>(null)
  const [moderateReason, setModerateReason] = useState('')
  const [moderating, setModerating] = useState(false)
  const [uploadingMedia, setUploadingMedia] = useState(false)

  // Comments & Reports state
  const [comments, setComments] = useState<StoryComment[]>([])
  const [newComment, setNewComment] = useState('')
  const [submittingComment, setSubmittingComment] = useState(false)
  const [reportModal, setReportModal] = useState(false)
  const [reportReason, setReportReason] = useState('')
  const [reporting, setReporting] = useState(false)
  const [reportSubmitted, setReportSubmitted] = useState(false)

  const activeFamily = families.find(f => f.id === (story?.family_id || activeFamilyId))
  const isAuthor = user?.id === story?.storyteller_id
  const isOwner = isAuthor || user?.role === 'admin'
  const isFamilyAdmin = activeFamily?.my_role === 'admin' || user?.role === 'admin'
  const isFamilyMod = isFamilyAdmin || activeFamily?.my_role === 'moderator'

  useEffect(() => {
    const refreshMedia = () => {
      authApi.getMediaToken().then(res => setMediaToken(res.data.media_token)).catch(() => {})
    }
    refreshMedia()
    const timer = setInterval(refreshMedia, 90000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (id) loadStory(id)
  }, [id])

  const loadStory = async (storyId: string) => {
    try {
      const res = await storiesApi.get(storyId)
      setStory(res.data)
      if (res.data.family_id) {
        mediaApi.list(res.data.family_id, storyId)
          .then(m => setStoryMedia(m.data))
          .catch(() => {})
      }
      communityApi.listComments(storyId)
        .then(c => setComments(c.data))
        .catch(() => {})
    } finally {
      setLoading(false)
    }
  }

  const handleEnrich = async () => {
    if (!story) return
    setEnriching(true)
    try {
      const res = await storiesApi.enrich(story.id)
      setStory(res.data)
    } finally {
      setEnriching(false)
    }
  }

  const startEditSegment = (idx: number, currentText: string) => {
    setEditingSegmentIdx(idx)
    setEditText(currentText)
  }

  const saveSegment = async (idx: number) => {
    if (!story) return
    setSavingSegment(true)
    try {
      const res = await storiesApi.editSegments(story.id, [{ index: idx, text: editText }])
      setStory({ ...story, segments: res.data })
      setEditingSegmentIdx(null)
    } finally {
      setSavingSegment(false)
    }
  }

  const handleDeletePermanent = async () => {
    if (!story) return
    try {
      await storiesApi.delete(story.id)
      navigate(user?.role === 'admin' ? '/admin' : '/dashboard')
    } catch {
      alert('Could not delete story.')
    }
  }

  const handleModerate = async (action: 'hide' | 'trash' | 'restore' | 'request_review', reason?: string) => {
    if (!story) return
    setModerating(true)
    try {
      const res = await storiesApi.moderate(story.id, action, reason)
      setStory(res.data)
      setModerateModal(null)
      setModerateReason('')
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Moderation action failed.')
    } finally {
      setModerating(false)
    }
  }

  const handleStoryMediaUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !story?.family_id) return
    setUploadingMedia(true)
    try {
      const res = await mediaApi.upload(story.family_id, file, { story_id: story.id, title: file.name })
      setStoryMedia(prev => [res.data, ...prev])
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Could not upload file.')
    } finally {
      setUploadingMedia(false)
      e.target.value = ''
    }
  }

  const handleExport = async () => {
    if (!story) return
    try {
      const res = await storiesApi.exportZip(story.id)
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/zip' }))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `story_${story.id.slice(0, 8)}.zip`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch {
      alert('Could not export story archive.')
    }
  }

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!story || !newComment.trim()) return
    setSubmittingComment(true)
    try {
      const res = await communityApi.addComment(story.id, newComment.trim())
      setComments(prev => [...prev, res.data])
      setNewComment('')
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Could not post comment.')
    } finally {
      setSubmittingComment(false)
    }
  }

  const handleDeleteComment = async (commentId: string) => {
    try {
      await communityApi.deleteComment(commentId)
      setComments(prev => prev.filter(c => c.id !== commentId))
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Could not delete comment.')
    }
  }

  const handleReportStory = async () => {
    if (!story || !reportReason.trim()) return
    setReporting(true)
    try {
      await communityApi.reportStory(story.id, reportReason.trim())
      setReportModal(false)
      setReportReason('')
      setReportSubmitted(true)
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Could not submit report.')
    } finally {
      setReporting(false)
    }
  }

  if (loading) {
    return (
      <div style={{ maxWidth: 900, margin: '40px auto', padding: '0 20px' }}>
        <div className="glass skeleton" style={{ height: 400 }} />
      </div>
    )
  }

  if (!story) {
    return (
      <div style={{ maxWidth: 600, margin: '60px auto', textAlign: 'center' }}>
        <h2>Story not found</h2>
        <button className="btn btn-primary" onClick={() => navigate(-1)} style={{ marginTop: 16 }}>
          Go back
        </button>
      </div>
    )
  }

  const audioSrc = story?.id && mediaToken
    ? `${API_BASE_URL}/stories/${story.id}/audio?token=${encodeURIComponent(mediaToken)}`
    : ''
  const modStatus = story.moderation_status || 'active'

  return (
    <div style={{ maxWidth: 940, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Back button & actions bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 10 }}>
        <button className="btn btn-ghost btn-sm" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} />
          <span>Back</span>
        </button>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {isOwner && (
            <button
              className="btn btn-secondary btn-sm"
              onClick={handleEnrich}
              disabled={enriching}
              title="Re-run AI extraction of summary, keywords, people, and places"
            >
              <Sparkles size={14} color="var(--color-amber-400)" />
              <span>{enriching ? 'Enriching…' : 'AI Enrich'}</span>
            </button>
          )}

          <button
            type="button"
            onClick={handleExport}
            className="btn btn-secondary btn-sm"
            title="Download ZIP package with original audio, transcripts, and metadata"
          >
            <Download size={14} />
            <span>Export Archive (ZIP)</span>
          </button>

          {(isAuthor || isFamilyMod) && modStatus !== 'trashed' && (
            <button
              className="btn btn-secondary btn-sm"
              style={{ color: '#ef4444' }}
              onClick={() => setModerateModal('trash')}
              title="Move to recoverable trash"
            >
              <Trash2 size={14} />
              <span>Move to Trash</span>
            </button>
          )}

          {isFamilyAdmin && modStatus !== 'active' && (
            <button
              className="btn btn-primary btn-sm"
              onClick={() => handleModerate('restore')}
              disabled={moderating}
            >
              <RotateCcw size={14} />
              <span>Restore</span>
            </button>
          )}

          {(isAuthor || user?.role === 'admin') && modStatus === 'trashed' && (
            <button
              className="btn btn-danger btn-sm"
              onClick={() => setDeleteConfirm(true)}
              title="Permanently delete story and audio"
            >
              <Trash2 size={14} />
              <span>Delete Permanently</span>
            </button>
          )}

          {story.family_id && !isAuthor && (
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setReportModal(true)}
              title="Report inappropriate content to family moderators"
            >
              <Flag size={14} color="var(--color-warning)" />
              <span>{reportSubmitted ? 'Reported' : 'Report'}</span>
            </button>
          )}
        </div>
      </div>

      {/* Moderation / Trash Alert Banner */}
      {modStatus !== 'active' && (
        <div style={{
          background: 'var(--color-amber-100)',
          border: '1px solid rgba(77, 100, 61, 0.35)',
          borderRadius: 'var(--radius-md)',
          padding: '14px 18px',
          marginBottom: 20,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 12,
        }}>
          <div>
            <div style={{ fontWeight: 700, fontSize: 14, color: 'var(--color-amber-400)', marginBottom: 4 }}>
              Status: {modStatus === 'hidden' ? 'Hidden from Family Portal' : modStatus === 'trashed' ? 'In Recoverable Trash' : 'Review Requested by Author'}
            </div>
            <div style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
              {story.moderation_reason || 'This story is currently hidden from general family viewing.'}
            </div>
          </div>

          {isAuthor && (modStatus === 'hidden' || modStatus === 'trashed') && (
            <button className="btn btn-primary btn-sm" onClick={() => setModerateModal('request_review')}>
              <Send size={13} />
              <span>Request Review</span>
            </button>
          )}
        </div>
      )}

      {/* Moderation Reason Modal */}
      {moderateModal && (
        <div className="modal-backdrop" onClick={() => setModerateModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3 style={{ fontSize: 18, marginBottom: 10 }}>
              {moderateModal === 'hide' ? 'Hide Story from Family Portal' :
               moderateModal === 'trash' ? 'Move Story to Recoverable Trash' :
               'Request Moderation Review'}
            </h3>
            <p style={{ fontSize: 13, color: 'var(--color-text-secondary)', marginBottom: 14 }}>
              {moderateModal === 'request_review'
                ? 'Explain what you updated or why this story should be restored for your family.'
                : 'Provide a brief reason (logged in the family moderation audit trail and shared with the author).'}
            </p>
            <textarea
              className="input"
              rows={3}
              placeholder={moderateModal === 'request_review' ? 'Note for family moderators…' : 'Reason…'}
              value={moderateReason}
              onChange={e => setModerateReason(e.target.value)}
              style={{ marginBottom: 16 }}
            />
            <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary btn-sm" onClick={() => setModerateModal(null)}>Cancel</button>
              <button
                className="btn btn-primary btn-sm"
                disabled={moderating}
                onClick={() => handleModerate(moderateModal, moderateReason)}
              >
                {moderating ? 'Saving…' : 'Confirm'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Report Story Modal */}
      {reportModal && (
        <div className="modal-backdrop" onClick={() => setReportModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3 style={{ fontSize: 18, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Flag size={18} color="var(--color-warning)" />
              Report Story to Family Moderators
            </h3>
            <p style={{ fontSize: 13, color: 'var(--color-text-secondary)', marginBottom: 14 }}>
              Let your family administrators or moderators know why this story needs attention.
            </p>
            <textarea
              className="input"
              rows={3}
              placeholder="Describe the concern (e.g. incorrect dates, private information, sensitive content)…"
              value={reportReason}
              onChange={e => setReportReason(e.target.value)}
              style={{ marginBottom: 16 }}
            />
            <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary btn-sm" onClick={() => setReportModal(false)}>Cancel</button>
              <button
                className="btn btn-primary btn-sm"
                disabled={reporting || !reportReason.trim()}
                onClick={handleReportStory}
              >
                {reporting ? 'Submitting…' : 'Submit Report'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Permanent Delete Confirmation Modal */}
      {deleteConfirm && (
        <div className="modal-backdrop" onClick={() => setDeleteConfirm(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, color: '#ef4444', marginBottom: 12 }}>
              <AlertTriangle size={24} />
              <h3 style={{ fontSize: 18, color: 'var(--color-text-primary)' }}>Permanently Delete Story?</h3>
            </div>
            <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 20 }}>
              This will permanently erase "{story.title || 'Untitled'}", including the audio recording, transcripts, and metadata.
            </p>
            <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary btn-sm" onClick={() => setDeleteConfirm(false)}>Cancel</button>
              <button className="btn btn-danger btn-sm" onClick={handleDeletePermanent}>Delete Forever</button>
            </div>
          </div>
        </div>
      )}

      {/* Main Story Content */}
      <div className="story-detail-grid">
        {/* Left Column: Audio + Transcript + Attached Photos */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Header */}
          <div className="glass" style={{ padding: 24 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 10 }}>
              <h1 style={{ fontSize: 28, fontFamily: 'var(--font-serif)', margin: 0 }}>
                {story.title || 'Untitled Story'}
              </h1>
              {story.life_stage && (
                <span className="tag tag-amber" style={{ fontSize: 12 }}>
                  {story.life_stage}
                </span>
              )}
            </div>
            <p style={{ fontSize: 15, color: 'var(--color-text-secondary)', lineHeight: 1.6 }}>
              {story.summary || 'Summary is being generated…'}
            </p>
          </div>

          {/* Audio player */}
          {audioSrc && (
            <div className="glass" style={{ padding: 20 }}>
              <h3 style={{ fontSize: 15, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Volume2 size={16} color="var(--color-amber-400)" />
                Listen to Original Audio
              </h3>
              <AudioPlayer src={audioSrc} segments={story.segments} />
            </div>
          )}

          {/* Attached Photos & Videos */}
          {story.family_id && (
            <div className="glass" style={{ padding: 20 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <h3 style={{ fontSize: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Image size={16} color="var(--color-amber-400)" />
                  Photos & Videos ({storyMedia.length})
                </h3>
                {isOwner && (
                  <label className="btn btn-secondary btn-sm" style={{ cursor: 'pointer' }}>
                    <Upload size={13} />
                    <span>{uploadingMedia ? 'Uploading…' : 'Attach Photo/Video'}</span>
                    <input type="file" accept="image/*,video/*" hidden onChange={handleStoryMediaUpload} disabled={uploadingMedia} />
                  </label>
                )}
              </div>

              {storyMedia.length === 0 ? (
                <p style={{ fontSize: 13, color: 'var(--color-text-muted)' }}>No photos or videos attached to this story yet.</p>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 10 }}>
                  {storyMedia.map(m => (
                    <div key={m.id} style={{ borderRadius: 8, overflow: 'hidden', background: 'var(--color-surface-2)', border: '1px solid var(--color-border)' }}>
                      {m.media_type === 'photo' ? (
                        <img src={mediaApi.fileUrl(m.id, mediaToken)} alt={m.title || ''} style={{ width: '100%', height: 120, objectFit: 'cover' }} />
                      ) : (
                        <video src={mediaApi.fileUrl(m.id, mediaToken)} controls style={{ width: '100%', height: 120, objectFit: 'cover' }} />
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Interactive Editable Transcript */}
          <div className="glass" style={{ padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <h3 style={{ fontSize: 18 }}>Transcript</h3>
              {isOwner && (
                <span style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>
                  Click edit to correct any misheard word
                </span>
              )}
            </div>

            {story.segments && story.segments.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {story.segments.map((seg, idx) => (
                  <div
                    key={seg.id}
                    style={{
                      background: 'var(--color-surface-2)',
                      borderRadius: 'var(--radius-sm)',
                      padding: 14,
                      position: 'relative',
                    }}
                  >
                    <div style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      fontSize: 12,
                      color: 'var(--color-text-muted)',
                      marginBottom: 6,
                    }}>
                      <span>
                        {Math.floor(seg.start_sec / 60)}:{String(Math.floor(seg.start_sec % 60)).padStart(2, '0')} –{' '}
                        {Math.floor(seg.end_sec / 60)}:{String(Math.floor(seg.end_sec % 60)).padStart(2, '0')}
                      </span>

                      {isOwner && editingSegmentIdx !== (seg.segment_index ?? idx) && (
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ padding: '2px 8px', fontSize: 12 }}
                          onClick={() => startEditSegment(seg.segment_index ?? idx, seg.edited_text || seg.text)}
                          title="Edit this sentence"
                        >
                          <Edit3 size={12} />
                          <span>Edit</span>
                        </button>
                      )}
                    </div>

                    {editingSegmentIdx === (seg.segment_index ?? idx) ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        <textarea
                          className="input"
                          rows={2}
                          value={editText}
                          onChange={e => setEditText(e.target.value)}
                          style={{ fontSize: 14 }}
                        />
                        <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
                          <button className="btn btn-ghost btn-sm" onClick={() => setEditingSegmentIdx(null)}>
                            Cancel
                          </button>
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() => saveSegment(seg.segment_index ?? idx)}
                            disabled={savingSegment}
                          >
                            <Save size={12} />
                            <span>Save</span>
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p style={{ fontSize: 15, lineHeight: 1.6, color: 'var(--color-text-primary)' }}>
                        {seg.edited_text || seg.text}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ fontSize: 15, lineHeight: 1.7, color: 'var(--color-text-secondary)', whiteSpace: 'pre-line' }}>
                {story.full_transcript || 'No transcript available.'}
              </p>
            )}
          </div>

          {/* Family Comments */}
          <div className="glass" style={{ padding: 24 }}>
            <h3 style={{ fontSize: 18, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <MessageSquare size={18} color="var(--color-amber-400)" />
              Family Comments ({comments.length})
            </h3>

            {comments.length === 0 ? (
              <p style={{ fontSize: 13, color: 'var(--color-text-muted)', marginBottom: 16 }}>
                No comments yet. Share a memory or note with your family below.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 18 }}>
                {comments.map(c => (
                  <div
                    key={c.id}
                    style={{
                      background: 'var(--color-surface-2)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '12px 14px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'flex-start',
                      gap: 10,
                    }}
                  >
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 4 }}>
                        {c.author_name}{' '}
                        <span style={{ fontSize: 11, fontWeight: 400, color: 'var(--color-text-muted)', marginLeft: 6 }}>
                          {new Date(c.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', lineHeight: 1.5, margin: 0 }}>
                        {c.content}
                      </p>
                    </div>
                    {(user?.id === c.user_id || isFamilyMod) && (
                      <button
                        className="btn btn-ghost btn-sm"
                        onClick={() => handleDeleteComment(c.id)}
                        title="Delete comment"
                        style={{ padding: '4px 6px', color: '#ef4444' }}
                      >
                        <Trash2 size={13} />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleAddComment} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <textarea
                className="input"
                rows={2}
                placeholder="Write a comment or appreciation for this story…"
                value={newComment}
                onChange={e => setNewComment(e.target.value)}
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <button
                  type="submit"
                  className="btn btn-primary btn-sm"
                  disabled={submittingComment || !newComment.trim()}
                >
                  <Send size={13} />
                  <span>{submittingComment ? 'Posting…' : 'Post Comment'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Right Column: Tags, Metadata & Privacy */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <TagEditor story={story} onUpdate={updated => setStory(updated)} />
        </div>
      </div>
    </div>
  )
}
