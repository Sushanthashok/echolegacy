import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Users, Activity, Trash2, AlertTriangle, RefreshCw, BookOpen, ExternalLink } from 'lucide-react'
import client from '../api/client'
import { storiesApi, type Story } from '../api/stories'

interface AuditLog {
  id: string
  user_id: string | null
  action: string
  resource_type: string | null
  resource_id: string | null
  detail: string | null
  ip_address: string | null
  timestamp: string | null
}

interface UserSummary {
  id: string
  email: string
  name: string
  role: string
  is_active: boolean
  created_at: string | null
}

export const AdminPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [users, setUsers] = useState<UserSummary[]>([])
  const [stories, setStories] = useState<Story[]>([])
  const [, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<'stories' | 'audit' | 'users'>('stories')
  const [clearDataConfirm, setClearDataConfirm] = useState(false)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [logsRes, usersRes, storiesRes] = await Promise.all([
        client.get<AuditLog[]>('/admin/audit-log?limit=50'),
        client.get<UserSummary[]>('/admin/users'),
        storiesApi.list(0, 100),
      ])
      setLogs(logsRes.data)
      setUsers(usersRes.data)
      setStories(storiesRes.data)
    } finally {
      setLoading(false)
    }
  }

  const handleDeleteStory = async (storyId: string) => {
    setDeletingId(storyId)
    try {
      await storiesApi.delete(storyId)
      setStories(prev => prev.filter(s => s.id !== storyId))
    } catch {
      alert('Failed to delete story.')
    } finally {
      setDeletingId(null)
    }
  }

  const handleDeleteDrafts = async () => {
    try {
      const res = await client.delete<{ deleted_count: number; message: string }>('/admin/delete-drafts')
      loadData()
      alert(res.data.message)
    } catch {
      alert('Failed to delete unfinished drafts.')
    }
  }

  const handleDeleteAll = async () => {
    try {
      await client.delete('/admin/delete-all-data')
      setClearDataConfirm(false)
      loadData()
      alert('All stories and interview sessions have been deleted.')
    } catch (err) {
      alert('Failed to clear data.')
    }
  }

  return (
    <div style={{ maxWidth: 1040, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Title */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 28 }}>
        <div>
          <h1 style={{ fontSize: 28, marginBottom: 4 }}>System Administration</h1>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: 14 }}>
            Audit compliance, user roles, and security controls
          </p>
        </div>

        <button className="btn btn-secondary btn-sm" onClick={loadData}>
          <RefreshCw size={14} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Danger Zone: Clear Data */}
      <div style={{
        background: 'rgba(239, 68, 68, 0.08)',
        border: '1px solid rgba(239, 68, 68, 0.25)',
        borderRadius: 'var(--radius-lg)',
        padding: '16px 20px',
        marginBottom: 28,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 12,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <AlertTriangle size={20} color="#ef4444" />
          <div>
            <div style={{ fontWeight: 600, fontSize: 14, color: '#ef4444' }}>Data Privacy & Erasure</div>
            <div style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
              Right to be forgotten: purge all stories, segments, and audio files from storage.
            </div>
          </div>
        </div>

        <button className="btn btn-danger btn-sm" onClick={() => setClearDataConfirm(true)}>
          <Trash2 size={14} />
          <span>Purge All Stories</span>
        </button>
      </div>

      {/* Confirmation Modal */}
      {clearDataConfirm && (
        <div className="modal-backdrop" onClick={() => setClearDataConfirm(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3 style={{ color: '#ef4444', marginBottom: 12 }}>Confirm Data Erasure</h3>
            <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 20 }}>
              Are you sure you want to delete all stories and recordings? This action is permanent and logged in the audit trail.
            </p>
            <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary btn-sm" onClick={() => setClearDataConfirm(false)}>Cancel</button>
              <button className="btn btn-danger btn-sm" onClick={handleDeleteAll}>Confirm Delete</button>
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
        <button
          className={`btn btn-sm ${activeTab === 'stories' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setActiveTab('stories')}
        >
          <BookOpen size={14} />
          <span>Stories & Drafts ({stories.length})</span>
        </button>
        <button
          className={`btn btn-sm ${activeTab === 'audit' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setActiveTab('audit')}
        >
          <Activity size={14} />
          <span>Audit Log ({logs.length})</span>
        </button>
        <button
          className={`btn btn-sm ${activeTab === 'users' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setActiveTab('users')}
        >
          <Users size={14} />
          <span>User Management ({users.length})</span>
        </button>
      </div>

      {/* Tab 0: Stories & Drafts */}
      {activeTab === 'stories' && (
        <div className="glass" style={{ padding: 20, overflowX: 'auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
            <span style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
              Manage and delete individual stories or unfinished draft interviews.
            </span>
            {stories.some(s => s.status === 'draft' || s.status === 'in_progress') && (
              <button className="btn btn-secondary btn-sm" onClick={handleDeleteDrafts} style={{ color: '#ef4444', borderColor: 'rgba(239,68,68,0.3)' }}>
                <Trash2 size={14} />
                <span>Delete All Unfinished Drafts ({stories.filter(s => s.status === 'draft' || s.status === 'in_progress').length})</span>
              </button>
            )}
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--color-border)', textAlign: 'left', color: 'var(--color-text-muted)' }}>
                <th style={{ padding: '8px 12px' }}>Title</th>
                <th style={{ padding: '8px 12px' }}>Status</th>
                <th style={{ padding: '8px 12px' }}>Visibility</th>
                <th style={{ padding: '8px 12px' }}>Created</th>
                <th style={{ padding: '8px 12px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {stories.map((s) => (
                <tr key={s.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 600 }}>
                    {s.title || <span style={{ color: 'var(--color-text-muted)', fontStyle: 'italic' }}>Untitled Memory</span>}
                  </td>
                  <td style={{ padding: '10px 12px' }}>
                    <span className={`tag ${s.status === 'published' || s.status === 'completed' ? 'tag-green' : 'tag-amber'}`} style={{ fontSize: 11 }}>
                      {s.status}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-secondary)' }}>{s.permission}</td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-muted)', whiteSpace: 'nowrap' }}>
                    {s.created_at ? new Date(s.created_at).toLocaleDateString() : '—'}
                  </td>
                  <td style={{ padding: '10px 12px', textAlign: 'right', whiteSpace: 'nowrap' }}>
                    <div style={{ display: 'inline-flex', gap: 8 }}>
                      <Link to={`/stories/${s.id}`} className="btn btn-ghost btn-sm" title="Open story">
                        <ExternalLink size={13} />
                      </Link>
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDeleteStory(s.id)}
                        disabled={deletingId === s.id}
                        title="Delete story permanently"
                      >
                        <Trash2 size={13} />
                        <span>{deletingId === s.id ? 'Deleting…' : 'Delete'}</span>
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 1: Audit Log */}
      {activeTab === 'audit' && (
        <div className="glass" style={{ padding: 20, overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--color-border)', textAlign: 'left', color: 'var(--color-text-muted)' }}>
                <th style={{ padding: '8px 12px' }}>Timestamp</th>
                <th style={{ padding: '8px 12px' }}>Action</th>
                <th style={{ padding: '8px 12px' }}>Resource</th>
                <th style={{ padding: '8px 12px' }}>Details</th>
                <th style={{ padding: '8px 12px' }}>IP</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-secondary)', whiteSpace: 'nowrap' }}>
                    {log.timestamp ? new Date(log.timestamp).toLocaleString() : '—'}
                  </td>
                  <td style={{ padding: '10px 12px' }}>
                    <span className="tag tag-amber" style={{ fontSize: 11 }}>
                      {log.action}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-secondary)' }}>
                    {log.resource_type || '—'} {log.resource_id ? `(${log.resource_id.slice(0, 8)})` : ''}
                  </td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-muted)', maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {log.detail || '—'}
                  </td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-muted)', fontSize: 12 }}>
                    {log.ip_address || '127.0.0.1'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 2: Users */}
      {activeTab === 'users' && (
        <div className="glass" style={{ padding: 20, overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--color-border)', textAlign: 'left', color: 'var(--color-text-muted)' }}>
                <th style={{ padding: '8px 12px' }}>Name</th>
                <th style={{ padding: '8px 12px' }}>Email</th>
                <th style={{ padding: '8px 12px' }}>Role</th>
                <th style={{ padding: '8px 12px' }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 600 }}>{u.name}</td>
                  <td style={{ padding: '10px 12px', color: 'var(--color-text-secondary)' }}>{u.email}</td>
                  <td style={{ padding: '10px 12px' }}>
                    <span className={`tag ${u.role === 'admin' ? 'tag-amber' : u.role === 'storyteller' ? 'tag-green' : 'tag-blue'}`}>
                      {u.role}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px', color: u.is_active ? 'var(--color-success)' : 'var(--color-error)' }}>
                    {u.is_active ? 'Active' : 'Disabled'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
