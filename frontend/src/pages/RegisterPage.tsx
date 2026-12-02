import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { UserPlus, Mail, Key, User, Users, Shield, AlertCircle, CheckCircle2 } from 'lucide-react'
import { authApi } from '../api/auth'
import { familiesApi, type InvitePreview } from '../api/families'
import { useAuthStore } from '../store/authStore'

export const RegisterPage: React.FC = () => {
  const [searchParams] = useSearchParams()
  const initialCode = searchParams.get('code') || ''

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [inviteCode, setInviteCode] = useState(initialCode)
  const [invitePreview, setInvitePreview] = useState<InvitePreview | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const { login } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    const trimmed = inviteCode.trim()
    if (trimmed.length >= 4) {
      familiesApi.previewInvite(trimmed)
        .then(res => setInvitePreview(res.data))
        .catch(() => setInvitePreview(null))
    } else {
      setInvitePreview(null)
    }
  }, [inviteCode])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      await authApi.register({
        name,
        email,
        password,
        invite_code: inviteCode.trim() || undefined,
      })
      // Auto-login upon successful registration
      const loginRes = await authApi.login({ email, password })
      const userFamilies = loginRes.data.families || []
      login(
        loginRes.data.access_token,
        {
          id: loginRes.data.user_id,
          name,
          email,
          role: loginRes.data.role,
        },
        userFamilies,
        loginRes.data.refresh_token ?? null,
        loginRes.data.media_token ?? null
      )

      if (userFamilies.length > 0) {
        navigate('/family-portal')
      } else {
        navigate('/families')
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Registration failed. Please check your inputs.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 480, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
      <div className="glass" style={{ padding: 32 }}>
        <h1 style={{ fontSize: 24, marginBottom: 8, textAlign: 'center' }}>Create Your Account</h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: 14, textAlign: 'center', marginBottom: 24 }}>
          Join EchoLegacy to create a private family archive or join your relatives
        </p>

        {invitePreview && (
          <div style={{
            background: 'rgba(16, 185, 129, 0.1)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            borderRadius: 'var(--radius-sm)',
            padding: '10px 14px',
            marginBottom: 18,
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            color: '#10b981',
            fontSize: 13,
          }}>
            <CheckCircle2 size={16} />
            <span>
              Invited to join <strong>{invitePreview.family_name}</strong> as <strong>{invitePreview.role}</strong>
            </span>
          </div>
        )}

        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: 'var(--radius-sm)',
            padding: '10px 14px',
            marginBottom: 20,
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            color: '#ef4444',
            fontSize: 14,
          }}>
            <AlertCircle size={16} />
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div>
            <label style={{ display: 'block', fontSize: 13, marginBottom: 6, color: 'var(--color-text-secondary)' }}>
              Full Name
            </label>
            <div style={{ position: 'relative' }}>
              <User size={16} style={{ position: 'absolute', left: 14, top: 14, color: 'var(--color-text-muted)' }} />
              <input
                id="register-name"
                type="text"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="Suresh Kumar"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: 13, marginBottom: 6, color: 'var(--color-text-secondary)' }}>
              Email Address
            </label>
            <div style={{ position: 'relative' }}>
              <Mail size={16} style={{ position: 'absolute', left: 14, top: 14, color: 'var(--color-text-muted)' }} />
              <input
                id="register-email"
                type="email"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="suresh@family.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: 13, marginBottom: 6, color: 'var(--color-text-secondary)' }}>
              Password
            </label>
            <div style={{ position: 'relative' }}>
              <Key size={16} style={{ position: 'absolute', left: 14, top: 14, color: 'var(--color-text-muted)' }} />
              <input
                id="register-password"
                type="password"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
              />
            </div>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: 13, marginBottom: 6, color: 'var(--color-text-secondary)' }}>
              Family Invite Code <span style={{ color: 'var(--color-text-muted)' }}>(optional — or create a family next)</span>
            </label>
            <div style={{ position: 'relative' }}>
              <Users size={16} style={{ position: 'absolute', left: 14, top: 14, color: 'var(--color-text-muted)' }} />
              <input
                id="register-invite-code"
                type="text"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="e.g. KUMAR-48F2 (leave blank to create new)"
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
              />
            </div>
          </div>

          <div style={{
            background: 'var(--color-amber-100)',
            border: '1px solid rgba(77, 100, 61, 0.2)',
            borderRadius: 'var(--radius-sm)',
            padding: 12,
            display: 'flex',
            gap: 10,
            fontSize: 12,
            color: 'var(--color-text-secondary)',
            lineHeight: 1.5,
          }}>
            <Shield size={16} color="var(--color-amber-400)" style={{ flexShrink: 0, marginTop: 2 }} />
            <span>
              <strong>Private by Design:</strong> Every family gets its own isolated space. Outsiders can never view or search your family's stories.
            </span>
          </div>

          <button
            id="register-submit"
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%', marginTop: 4 }}
            disabled={loading}
          >
            <UserPlus size={16} />
            {loading ? 'Creating Account…' : 'Continue'}
          </button>
        </form>

        <p style={{ textAlign: 'center', fontSize: 13, color: 'var(--color-text-muted)', marginTop: 24 }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--color-amber-400)', textDecoration: 'none', fontWeight: 600 }}>
            Log in
          </Link>
        </p>
      </div>
    </div>
  )
}
