import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LogIn, Key, Mail, AlertCircle, Sparkles } from 'lucide-react'
import { authApi } from '../api/auth'
import { useAuthStore } from '../store/authStore'

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  React.useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    if (params.get('expired') === '1') {
      setError('Your session has expired. Please sign in again.')
    }
  }, [])

  const { login } = useAuthStore()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      const res = await authApi.login({ email, password })
      const userFamilies = res.data.families || []
      login(
        res.data.access_token,
        {
          id: res.data.user_id,
          name: res.data.name,
          email,
          role: res.data.role,
        },
        userFamilies,
        res.data.refresh_token ?? null,
        res.data.media_token ?? null
      )

      if (res.data.role === 'admin') {
        navigate('/admin')
      } else if (userFamilies.length === 0) {
        navigate('/families')
      } else if (res.data.role === 'storyteller') {
        navigate('/dashboard')
      } else {
        navigate('/family-portal')
      }
    } catch (err: any) {
      if (!err.response) {
        setError('Cannot connect to backend server (port 8000). Please check that the backend is running.')
      } else {
        setError(err.response?.data?.detail || 'Invalid email or password. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  const fillDemo = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail)
    setPassword(demoPass)
    setError(null)
  }

  return (
    <div style={{ maxWidth: 440, width: '100%', margin: 'auto', padding: '48px 20px' }} className="page-enter">
      <div className="glass" style={{ padding: 32 }}>
        <h1 style={{ fontSize: 24, marginBottom: 8, textAlign: 'center' }}>Welcome Back</h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: 14, textAlign: 'center', marginBottom: 24 }}>
          Sign in to access your oral history archive
        </p>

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
              Email Address
            </label>
            <div style={{ position: 'relative' }}>
              <Mail size={16} style={{ position: 'absolute', left: 14, top: 14, color: 'var(--color-text-muted)' }} />
              <input
                id="email-input"
                type="email"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="you@example.com"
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
                id="password-input"
                type="password"
                className="input"
                style={{ paddingLeft: 40 }}
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
          </div>

          <button
            type="submit"
            id="login-button"
            className="btn btn-primary"
            style={{ width: '100%', marginTop: 8 }}
            disabled={loading}
          >
            <LogIn size={16} />
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        {/* Demo Fast-Login Helpers (dev mode or explicit VITE_ENABLE_DEMO_LOGINS=true) */}
        {(import.meta.env.DEV || import.meta.env.VITE_ENABLE_DEMO_LOGINS === 'true') && (
          <div style={{ marginTop: 24, paddingTop: 20, borderTop: '1px solid var(--color-border)' }}>
            <p style={{ fontSize: 12, color: 'var(--color-text-muted)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Sparkles size={12} color="var(--color-amber-400)" /> Quick demo logins:
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'space-between' }}
                onClick={() => fillDemo('parvati@echolegacy.demo', 'demo1234')}
              >
                <span>Parvati Nair (Nair Family)</span>
                <span style={{ fontSize: 11, color: 'var(--color-amber-400)' }}>Load</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'space-between' }}
                onClick={() => fillDemo('kamla@echolegacy.demo', 'demo1234')}
              >
                <span>Kamla Mehta (Mehta Family)</span>
                <span style={{ fontSize: 11, color: 'var(--color-amber-400)' }}>Load</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'space-between' }}
                onClick={() => fillDemo('lucia@echolegacy.demo', 'demo1234')}
              >
                <span>Lucia Rossi (Rossi Family)</span>
                <span style={{ fontSize: 11, color: 'var(--color-amber-400)' }}>Load</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'space-between' }}
                onClick={() => fillDemo('arjun@echolegacy.demo', 'demo1234')}
              >
                <span>Arjun Nair (Family Member)</span>
                <span style={{ fontSize: 11, color: 'var(--color-amber-400)' }}>Load</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'space-between' }}
                onClick={() => fillDemo('admin@echolegacy.demo', 'admin1234')}
              >
                <span>Arthur (Admin)</span>
                <span style={{ fontSize: 11, color: 'var(--color-amber-400)' }}>Load</span>
              </button>
            </div>
          </div>
        )}

        <p style={{ textAlign: 'center', fontSize: 13, color: 'var(--color-text-muted)', marginTop: 24 }}>
          Don't have an account?{' '}
          <Link to="/register" style={{ color: 'var(--color-amber-400)', textDecoration: 'none', fontWeight: 600 }}>
            Sign up
          </Link>
        </p>
      </div>
    </div>
  )
}
