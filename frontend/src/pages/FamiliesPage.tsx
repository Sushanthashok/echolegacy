import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Users, Plus, KeyRound, Copy, Check, RefreshCw,
  MapPin, Shield, UserPlus, Trash2, ArrowRight, Crown, RotateCcw, EyeOff, History, Flag
} from 'lucide-react'
import {
  familiesApi,
  type FamilyMemberInfo,
  type FamilySummary,
  type InvitationInfo,
  type ModerationLogEntry,
  type ModerationReportEntry,
} from '../api/families'
import { storiesApi } from '../api/stories'
import { communityApi } from '../api/community'
import { WatercolorBrush } from '../components/WatercolorBrush'
import { useAuthStore } from '../store/authStore'

export const FamiliesPage: React.FC = () => {
  const { user, families, activeFamilyId, setFamilies, setActiveFamily } = useAuthStore()
  const navigate = useNavigate()

  // Create Family form
  const [familyName, setFamilyName] = useState('')
  const [description, setDescription] = useState('')
  const [location, setLocation] = useState('')
  const [creating, setCreating] = useState(false)

  // Join Family form
  const [joinCode, setJoinCode] = useState('')
  const [joining, setJoining] = useState(false)

  // Feedback
  const [error, setError] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)
  const [copiedKey, setCopiedKey] = useState<string | null>(null)

  // Active family details (members, invitations, moderation)
  const [members, setMembers] = useState<FamilyMemberInfo[]>([])
  const [invitations, setInvitations] = useState<InvitationInfo[]>([])
  const [flaggedStories, setFlaggedStories] = useState<any[]>([])
  const [openReports, setOpenReports] = useState<ModerationReportEntry[]>([])
  const [modLogs, setModLogs] = useState<ModerationLogEntry[]>([])
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState<'member' | 'moderator'>('member')
  const [inviting, setInviting] = useState(false)

  const activeFamily: FamilySummary | undefined = families.find(f => f.id === activeFamilyId) || families[0]
  const isFamAdmin = activeFamily?.my_role === 'admin'
  const isFamMod = isFamAdmin || activeFamily?.my_role === 'moderator'

  useEffect(() => {
    refreshMyFamilies()
  }, [])

  useEffect(() => {
    if (activeFamily) {
      loadFamilyDetails(activeFamily)
    } else {
      setMembers([])
      setInvitations([])
      setFlaggedStories([])
      setOpenReports([])
      setModLogs([])
    }
  }, [activeFamily?.id, activeFamily?.my_role])

  const refreshMyFamilies = async () => {
    try {
      const res = await familiesApi.listMy()
      setFamilies(res.data)
    } catch {
      // handled by interceptor
    }
  }

  const loadFamilyDetails = async (fam: FamilySummary) => {
    try {
      const mRes = await familiesApi.getMembers(fam.id)
      setMembers(mRes.data)
      if (fam.my_role === 'admin') {
        const iRes = await familiesApi.listInvitations(fam.id)
        setInvitations(iRes.data)
      } else {
        setInvitations([])
      }
      if (fam.my_role === 'admin' || fam.my_role === 'moderator') {
        const modRes = await familiesApi.getModerationQueue(fam.id)
        setFlaggedStories(modRes.data.flagged_stories)
        setOpenReports(modRes.data.reports || [])
        setModLogs(modRes.data.logs)
      } else {
        setFlaggedStories([])
        setOpenReports([])
        setModLogs([])
      }
    } catch {
      // ignore
    }
  }

  const handleCreateFamily = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccessMsg(null)
    setCreating(true)
    try {
      const res = await familiesApi.create({
        name: familyName,
        description: description || undefined,
        location: location || undefined,
      })
      setFamilies([...families, res.data])
      setActiveFamily(res.data.id)
      setFamilyName('')
      setDescription('')
      setLocation('')
      setSuccessMsg(`Created "${res.data.name}"! Share invite code ${res.data.invite_code} with your family members.`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not create family.')
    } finally {
      setCreating(false)
    }
  }

  const handleJoinFamily = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccessMsg(null)
    setJoining(true)
    try {
      const res = await familiesApi.join(joinCode)
      const exists = families.some(f => f.id === res.data.id)
      const updated = exists ? families.map(f => (f.id === res.data.id ? res.data : f)) : [...families, res.data]
      setFamilies(updated)
      setActiveFamily(res.data.id)
      setJoinCode('')
      setSuccessMsg(`Joined "${res.data.name}"!`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid invite code or token.')
    } finally {
      setJoining(false)
    }
  }

  const copyText = (text: string, key: string) => {
    navigator.clipboard.writeText(text)
    setCopiedKey(key)
    setTimeout(() => setCopiedKey(null), 2000)
  }

  const handleRotateCode = async () => {
    if (!activeFamily) return
    try {
      const res = await familiesApi.rotateCode(activeFamily.id)
      setFamilies(families.map(f => (f.id === activeFamily.id ? { ...f, invite_code: res.data.invite_code } : f)))
      setSuccessMsg(`Invite code rotated to ${res.data.invite_code}`)
    } catch {
      setError('Could not rotate invite code.')
    }
  }

  const handleRoleChange = async (targetUserId: string, newRole: string) => {
    if (!activeFamily) return
    try {
      await familiesApi.updateMemberRole(activeFamily.id, targetUserId, newRole)
      setMembers(members.map(m => (m.user_id === targetUserId ? { ...m, role: newRole } : m)))
      setSuccessMsg('Member role updated.')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not update member role.')
    }
  }

  const handleRemoveMember = async (targetUserId: string, name: string) => {
    if (!activeFamily || !window.confirm(`Remove ${name} from ${activeFamily.name}?`)) return
    try {
      await familiesApi.removeMember(activeFamily.id, targetUserId)
      setMembers(members.filter(m => m.user_id !== targetUserId))
      setSuccessMsg(`${name} was removed from ${activeFamily.name}.`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not remove member.')
    }
  }

  const handleTransferOwnership = async (targetUserId: string, name: string) => {
    if (!activeFamily || !window.confirm(`Transfer primary ownership of ${activeFamily.name} to ${name}?`)) return
    try {
      await familiesApi.transferOwnership(activeFamily.id, targetUserId)
      await refreshMyFamilies()
      await loadFamilyDetails(activeFamily)
      setSuccessMsg(`Primary ownership transferred to ${name}.`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not transfer ownership.')
    }
  }

  const handleDeleteFamily = async (fam: FamilySummary) => {
    if (
      !window.confirm(
        `Delete family "${fam.name}"? Members, invitations, timeline milestones, tree nodes, and family media will be removed. Stories will remain private to their authors.`
      )
    ) {
      return
    }
    setError(null)
    setSuccessMsg(null)
    try {
      await familiesApi.delete(fam.id)
      const remaining = families.filter(f => f.id !== fam.id)
      setFamilies(remaining)
      if (activeFamilyId === fam.id) {
        setActiveFamily(remaining[0]?.id ?? null)
      }
      setSuccessMsg(`Deleted family "${fam.name}".`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not delete family.')
    }
  }

  const handleRestoreStory = async (storyId: string) => {
    if (!activeFamily) return
    try {
      await storiesApi.moderate(storyId, 'restore')
      await loadFamilyDetails(activeFamily)
      setSuccessMsg('Story restored to the Family Portal.')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not restore story.')
    }
  }

  const handleResolveReport = async (
    reportId: string,
    status: 'resolved' | 'dismissed',
    moderateAction?: 'hide' | 'trash'
  ) => {
    if (!activeFamily) return
    try {
      await communityApi.resolveReport(reportId, status, moderateAction)
      await loadFamilyDetails(activeFamily)
      setSuccessMsg(
        moderateAction === 'hide'
          ? 'Report resolved and story hidden from Family Portal.'
          : `Report marked as ${status}.`
      )
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not resolve report.')
    }
  }

  const handlePermanentDelete = async (storyId: string) => {
    if (!activeFamily || !window.confirm('Permanently delete this story and its audio? This cannot be undone.')) return
    try {
      await storiesApi.delete(storyId)
      await loadFamilyDetails(activeFamily)
      setSuccessMsg('Story permanently deleted.')
    } catch {
      setError('Could not permanently delete story.')
    }
  }

  const handleCreateInvitation = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeFamily) return
    setInviting(true)
    setError(null)
    try {
      const res = await familiesApi.createInvitation(activeFamily.id, {
        invited_email: inviteEmail.trim() || undefined,
        role: inviteRole,
      })
      setInvitations([res.data, ...invitations])
      setInviteEmail('')
      setSuccessMsg('Invitation link generated! Copy and send it to your relative.')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create invitation.')
    } finally {
      setInviting(false)
    }
  }

  const handleRevokeInvitation = async (invId: string) => {
    if (!activeFamily) return
    try {
      await familiesApi.revokeInvitation(activeFamily.id, invId)
      setInvitations(invitations.map(i => (i.id === invId ? { ...i, status: 'revoked' } : i)))
    } catch {
      setError('Could not revoke invitation.')
    }
  }

  return (
    <div style={{ maxWidth: 1040, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {/* Header */}
      <div style={{ marginBottom: 32, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 16 }}>
        <div>
          <span className="eyebrow">EchoLegacy · Memories</span>
          <h1 style={{ fontSize: 36, fontWeight: 700, marginBottom: 2 }}>Family Spaces</h1>
          <WatercolorBrush width={250} />
          <p style={{ color: 'var(--color-text-secondary)', fontSize: 15, maxWidth: 520, lineHeight: 1.55 }}>
            Create a private archive of your family's memories, or join relatives with an invite code.
          </p>
        </div>

        {activeFamily && (
          <button className="btn btn-primary" onClick={() => navigate('/family-portal')}>
            <span>Open {activeFamily.name} Portal</span>
            <ArrowRight size={16} />
          </button>
        )}
      </div>

      {error && (
        <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: 'var(--radius-sm)', padding: '12px 16px', marginBottom: 20, color: '#ef4444', fontSize: 14 }}>
          {error}
        </div>
      )}

      {successMsg && (
        <div style={{ background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.3)', borderRadius: 'var(--radius-sm)', padding: '12px 16px', marginBottom: 20, color: '#10b981', fontSize: 14 }}>
          {successMsg}
        </div>
      )}

      {/* Create or Join Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))', gap: 24, marginBottom: 36, alignItems: 'stretch' }}>
        <div className="glass" style={{ padding: 28, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <h2 style={{ fontSize: 20, marginBottom: 6, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Plus size={18} color="var(--color-amber-400)" />
              Create a New Family
            </h2>
            <p style={{ fontSize: 13, color: 'var(--color-text-muted)', marginBottom: 18 }}>
              You automatically become the Family Administrator and get a private invite code for relatives.
            </p>
          </div>
          <form onSubmit={handleCreateFamily} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <input id="create-family-name" className="input" placeholder="Family Name * (e.g. Kumar Family)" value={familyName} onChange={e => setFamilyName(e.target.value)} required minLength={2} />
            <input className="input" placeholder="Description (optional)" value={description} onChange={e => setDescription(e.target.value)} />
            <input className="input" placeholder="Location / Hometown (optional)" value={location} onChange={e => setLocation(e.target.value)} />
            <button id="btn-create-family" type="submit" className="btn btn-primary" style={{ marginTop: 4 }} disabled={creating}>
              <Plus size={16} />
              <span>{creating ? 'Creating…' : 'Create Family Space'}</span>
            </button>
          </form>
        </div>

        <div className="glass" style={{ padding: 28, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 18 }}>
          <div>
            <h2 style={{ fontSize: 20, marginBottom: 6, display: 'flex', alignItems: 'center', gap: 8 }}>
              <KeyRound size={18} color="var(--color-amber-400)" />
              Join an Existing Family
            </h2>
            <p style={{ fontSize: 13, color: 'var(--color-text-muted)', marginBottom: 18 }}>
              Enter the Family Invite Code (like <code>KUMAR-48F2</code>) or invitation token shared by your Family Administrator.
            </p>
            <form onSubmit={handleJoinFamily} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <input id="join-family-code" className="input" placeholder="Enter code (e.g. KUMAR-48F2)" value={joinCode} onChange={e => setJoinCode(e.target.value)} required />
              <button id="btn-join-family" type="submit" className="btn btn-secondary" disabled={joining}>
                <Users size={16} />
                <span>{joining ? 'Joining…' : 'Join Family'}</span>
              </button>
            </form>
          </div>
          <div style={{ padding: 14, borderRadius: 'var(--radius-sm)', background: 'var(--color-amber-100)', border: '1px solid rgba(77, 100, 61, 0.2)', fontSize: 12, color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>
            <Shield size={14} style={{ display: 'inline', marginRight: 6, color: 'var(--color-amber-400)', verticalAlign: 'text-bottom' }} />
            One account can belong to multiple families and switch spaces anytime.
          </div>
        </div>
      </div>

      {/* Your Families Grid */}
      {families.length > 0 && (
        <div style={{ marginBottom: 36 }}>
          <h2 style={{ fontSize: 20, marginBottom: 16 }}>Your Families ({families.length})</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 260px), 1fr))', gap: 20, alignItems: 'stretch' }}>
            {families.map(fam => {
              const isActive = fam.id === activeFamily?.id
              return (
                <div
                  key={fam.id}
                  className="glass"
                  style={{
                    padding: 22,
                    border: isActive ? '1px solid var(--color-amber-500)' : '1px solid var(--color-border)',
                    background: isActive ? 'rgba(77, 100, 61, 0.06)' : undefined,
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: 16,
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8, marginBottom: 10 }}>
                      <h3 style={{ fontSize: 18, fontFamily: 'var(--font-serif)' }}>{fam.name}</h3>
                      <span className={`tag ${fam.my_role === 'admin' ? 'tag-amber' : fam.my_role === 'moderator' ? 'tag-blue' : 'tag-green'}`} style={{ fontSize: 11 }}>
                        {fam.is_primary_owner && <Crown size={10} />}
                        {fam.my_role === 'admin' ? 'Family Admin' : fam.my_role === 'moderator' ? 'Moderator' : 'Member'}
                      </span>
                    </div>
                    {fam.description && <p style={{ fontSize: 13, color: 'var(--color-text-secondary)', marginBottom: 10, lineHeight: 1.5 }}>{fam.description}</p>}
                    <div style={{ fontSize: 12, color: 'var(--color-text-muted)', display: 'flex', gap: 12 }}>
                      <span><Users size={12} style={{ display: 'inline', marginRight: 4 }} />{fam.member_count} members</span>
                      {fam.location && <span><MapPin size={12} style={{ display: 'inline', marginRight: 4 }} />{fam.location}</span>}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    {isActive ? (
                      <button className="btn btn-primary btn-sm" style={{ flex: 1 }} onClick={() => navigate('/family-portal')}>Active Space</button>
                    ) : (
                      <button className="btn btn-secondary btn-sm" style={{ flex: 1 }} onClick={() => setActiveFamily(fam.id)}>Switch to Family</button>
                    )}
                    {(fam.is_primary_owner || user?.role === 'admin') && (
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDeleteFamily(fam)}
                        title={`Delete ${fam.name}`}
                        aria-label={`Delete ${fam.name}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Active Family Members & Invitations */}
      {activeFamily && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))', gap: 20, marginBottom: 28 }}>
          {/* Members Roster + Role Management */}
          <div className="glass" style={{ padding: 24 }}>
            <h3 style={{ fontSize: 18, marginBottom: 14 }}>
              {activeFamily.name} — Members ({members.length})
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {members.map(m => (
                <div key={m.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 'var(--radius-sm)', background: 'var(--color-surface-2)', flexWrap: 'wrap' }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
                      {m.name}
                      {m.is_primary_owner && <span className="tag tag-amber" style={{ fontSize: 10 }}><Crown size={10} /> Owner</span>}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>{m.email}</div>
                  </div>

                  {isFamAdmin && !m.is_primary_owner ? (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <select
                        className="input"
                        style={{ width: 'auto', padding: '4px 8px', fontSize: 12, height: 30 }}
                        value={m.role}
                        onChange={e => handleRoleChange(m.user_id, e.target.value)}
                      >
                        <option value="member">Member</option>
                        <option value="moderator">Moderator</option>
                        <option value="admin">Admin</option>
                      </select>
                      {activeFamily.is_primary_owner && m.user_id !== user?.id && (
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => handleTransferOwnership(m.user_id, m.name)}
                          title="Transfer Primary Ownership (Legacy Transfer)"
                        >
                          <Crown size={13} color="var(--color-amber-400)" />
                        </button>
                      )}
                      {m.user_id !== user?.id && (
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => handleRemoveMember(m.user_id, m.name)}
                          title="Remove from family"
                        >
                          <Trash2 size={13} color="#ef4444" />
                        </button>
                      )}
                    </div>
                  ) : (
                    <span className={`tag ${m.role === 'admin' ? 'tag-amber' : m.role === 'moderator' ? 'tag-blue' : 'tag-green'}`} style={{ fontSize: 11 }}>
                      {m.role}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Invite Members (Admin only) */}
          {isFamAdmin && (
            <div className="glass" style={{ padding: 24 }}>
              <h3 style={{ fontSize: 18, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                <UserPlus size={18} color="var(--color-amber-400)" />
                Invite Relatives to {activeFamily.name}
              </h3>

              {activeFamily.invite_code && (
                <div style={{ background: 'var(--color-surface-2)', padding: 14, borderRadius: 'var(--radius-sm)', marginBottom: 18 }}>
                  <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginBottom: 6 }}>Family Invite Code</div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    <code style={{ fontSize: 16, fontWeight: 700, color: 'var(--color-amber-400)', letterSpacing: 1 }}>{activeFamily.invite_code}</code>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => copyText(activeFamily.invite_code || '', 'code')}>
                      {copiedKey === 'code' ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
                      <span>{copiedKey === 'code' ? 'Copied' : 'Copy Code'}</span>
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => copyText(`${window.location.origin}/register?code=${activeFamily.invite_code}`, 'link')}>
                      {copiedKey === 'link' ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
                      <span>{copiedKey === 'link' ? 'Copied Link' : 'Copy Link'}</span>
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={handleRotateCode} title="Rotate code">
                      <RefreshCw size={13} />
                    </button>
                  </div>
                </div>
              )}

              <form onSubmit={handleCreateInvitation} style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 16 }}>
                <div style={{ fontSize: 13, fontWeight: 600 }}>Create Personal Invitation Link</div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <input className="input" style={{ flex: 2, minWidth: 160 }} type="email" placeholder="Relative's email (optional)" value={inviteEmail} onChange={e => setInviteEmail(e.target.value)} />
                  <select className="input" style={{ flex: 1, minWidth: 110 }} value={inviteRole} onChange={e => setInviteRole(e.target.value as 'member' | 'moderator')}>
                    <option value="member">Member</option>
                    <option value="moderator">Moderator</option>
                  </select>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={inviting}>{inviting ? 'Generating…' : 'Create Link'}</button>
                </div>
              </form>

              {invitations.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 180, overflowY: 'auto' }}>
                  {invitations.slice(0, 6).map(inv => (
                    <div key={inv.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 10px', borderRadius: 'var(--radius-sm)', background: 'var(--color-surface-2)', fontSize: 12 }}>
                      <div>
                        <span style={{ fontWeight: 600 }}>{inv.invited_email || 'Anyone with link'}</span>
                        <span style={{ color: 'var(--color-text-muted)', marginLeft: 8 }}>({inv.role} • {inv.status})</span>
                      </div>
                      {inv.status === 'pending' && (
                        <div style={{ display: 'flex', gap: 6 }}>
                          <button type="button" className="btn btn-ghost btn-sm" onClick={() => copyText(`${window.location.origin}/register?code=${inv.token}`, inv.id)}>
                            {copiedKey === inv.id ? <Check size={12} color="#10b981" /> : <Copy size={12} />}
                          </button>
                          <button type="button" className="btn btn-ghost btn-sm" onClick={() => handleRevokeInvitation(inv.id)} title="Revoke">
                            <Trash2 size={12} color="#ef4444" />
                          </button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Moderation Queue, Recoverable Trash & Moderation Audit Log (Admin & Moderator) */}
      {activeFamily && isFamMod && (
        <div className="glass" style={{ padding: 24 }}>
          <h3 style={{ fontSize: 18, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
            <EyeOff size={18} color="var(--color-amber-400)" />
            Content Moderation & Recoverable Trash ({flaggedStories.length})
          </h3>

          {flaggedStories.length === 0 ? (
            <p style={{ fontSize: 13, color: 'var(--color-text-muted)', marginBottom: 20 }}>
              No hidden, trashed, or pending-review stories in {activeFamily.name}.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 24 }}>
              {flaggedStories.map(s => (
                <div key={s.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, padding: 12, borderRadius: 'var(--radius-sm)', background: 'var(--color-surface-2)', flexWrap: 'wrap' }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Link to={`/stories/${s.id}`} style={{ color: 'var(--color-text-primary)', textDecoration: 'none' }}>
                        {s.title || 'Untitled Memory'}
                      </Link>
                      <span className="tag tag-amber" style={{ fontSize: 11 }}>{s.moderation_status}</span>
                    </div>
                    {s.moderation_reason && (
                      <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', marginTop: 4 }}>{s.moderation_reason}</div>
                    )}
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    {(isFamAdmin || s.moderation_status !== 'trashed') && (
                      <button className="btn btn-primary btn-sm" onClick={() => handleRestoreStory(s.id)}>
                        <RotateCcw size={13} />
                        <span>Restore</span>
                      </button>
                    )}
                    {isFamAdmin && s.moderation_status === 'trashed' && (
                      <button className="btn btn-danger btn-sm" onClick={() => handlePermanentDelete(s.id)}>
                        <Trash2 size={13} />
                        <span>Delete Forever</span>
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Open Reports */}
          <div style={{ marginBottom: 22 }}>
            <h4 style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Flag size={14} color="var(--color-warning)" />
              Open Member Reports ({openReports.length})
            </h4>
            {openReports.length === 0 ? (
              <p style={{ fontSize: 13, color: 'var(--color-text-muted)' }}>No open story reports.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {openReports.map(rep => (
                  <div
                    key={rep.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 12,
                      padding: 12,
                      borderRadius: 'var(--radius-sm)',
                      background: 'var(--color-surface-2)',
                      flexWrap: 'wrap',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>
                        Reported by {rep.reporter_name} •{' '}
                        <Link to={`/stories/${rep.story_id}`} style={{ color: 'var(--color-amber-400)' }}>
                          View Story
                        </Link>
                      </div>
                      <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', marginTop: 4 }}>
                        Reason: {rep.reason}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      <button
                        className="btn btn-primary btn-sm"
                        onClick={() => handleResolveReport(rep.id, 'resolved', 'hide')}
                      >
                        Resolve & Hide
                      </button>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleResolveReport(rep.id, 'resolved')}
                      >
                        Resolve
                      </button>
                      <button
                        className="btn btn-ghost btn-sm"
                        onClick={() => handleResolveReport(rep.id, 'dismissed')}
                      >
                        Dismiss
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {modLogs.length > 0 && (
            <div>
              <h4 style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
                <History size={14} />
                Recent Moderation Audit Trail
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 200, overflowY: 'auto' }}>
                {modLogs.map(log => (
                  <div key={log.id} style={{ fontSize: 12, color: 'var(--color-text-secondary)', padding: '6px 10px', background: 'var(--color-surface-2)', borderRadius: 6, display: 'flex', justifyContent: 'space-between', gap: 10 }}>
                    <span>
                      <strong>{log.actor_name}</strong> performed <code>{log.action}</code> on "{log.story_title || 'Story'}"
                      {log.reason ? ` — ${log.reason}` : ''}
                    </span>
                    <span style={{ color: 'var(--color-text-muted)', whiteSpace: 'nowrap' }}>
                      {log.timestamp ? new Date(log.timestamp).toLocaleString() : ''}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
