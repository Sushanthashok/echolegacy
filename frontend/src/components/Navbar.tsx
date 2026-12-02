import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import {
  AudioLines, LogOut, User, Users, Settings, BookOpen,
  Home, Image, Bell, Calendar, GitFork, Menu, X
} from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import { familiesApi } from '../api/families'
import { notificationsApi, type NotificationItem } from '../api/media'

export const Navbar: React.FC = () => {
  const { user, families, activeFamilyId, setFamilies, setActiveFamily, logout, isAuthenticated } = useAuthStore()
  const navigate = useNavigate()
  const { pathname } = useLocation()

  const [unreadCount, setUnreadCount] = useState(0)
  const [notifs, setNotifs] = useState<NotificationItem[]>([])
  const [showNotifs, setShowNotifs] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  useEffect(() => {
    setMobileMenuOpen(false)
    setShowNotifs(false)
  }, [pathname])

  useEffect(() => {
    if (isAuthenticated && families.length === 0) {
      familiesApi.listMy().then(res => {
        if (res.data.length > 0) setFamilies(res.data)
      }).catch(() => {})
    }
  }, [isAuthenticated])

  useEffect(() => {
    if (!isAuthenticated) return
    const fetchNotifs = () => {
      if (typeof document !== 'undefined' && document.hidden) return
      notificationsApi.list()
        .then(res => {
          setUnreadCount(res.data.unread_count)
          setNotifs(res.data.items)
        })
        .catch(() => {})
    }
    fetchNotifs()
    const timer = setInterval(fetchNotifs, 30000)
    const onVisible = () => {
      if (!document.hidden) fetchNotifs()
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [isAuthenticated, pathname])

  const handleMarkAllRead = async () => {
    await notificationsApi.markAllRead().catch(() => {})
    setUnreadCount(0)
    setNotifs(prev => prev.map(n => ({ ...n, read_status: true })))
  }

  const handleNotifClick = async (n: NotificationItem) => {
    if (!n.read_status) {
      notificationsApi.markRead(n.id).catch(() => {})
      setUnreadCount(c => Math.max(0, c - 1))
      setNotifs(prev => prev.map(x => (x.id === n.id ? { ...x, read_status: true } : x)))
    }
    setShowNotifs(false)
    setMobileMenuOpen(false)
    if (n.story_id) navigate(`/stories/${n.story_id}`)
  }

  const handleLogout = () => {
    setMobileMenuOpen(false)
    logout()
    navigate('/login')
  }

  const isActive = (path: string) => pathname.startsWith(path) ? 'active' : ''
  const hasFamily = families.length > 0

  const renderNavLinks = (isMobile = false) => (
    <>
      <Link to="/families" className={`nav-link ${isActive('/families')}`} style={isMobile ? { width: '100%' } : undefined}>
        <Home size={15} style={{ display: 'inline', marginRight: 6 }} />
        Families
      </Link>
      {(hasFamily || user?.role === 'storyteller' || user?.role === 'admin') && (
        <Link to="/dashboard" className={`nav-link ${isActive('/dashboard')}`} style={isMobile ? { width: '100%' } : undefined}>
          <BookOpen size={15} style={{ display: 'inline', marginRight: 6 }} />
          My Stories
        </Link>
      )}
      {hasFamily && (
        <>
          <Link to="/family-portal" className={`nav-link ${isActive('/family-portal')}`} style={isMobile ? { width: '100%' } : undefined}>
            <Users size={15} style={{ display: 'inline', marginRight: 6 }} />
            Family Portal
          </Link>
          <Link to="/timeline" className={`nav-link ${isActive('/timeline')}`} style={isMobile ? { width: '100%' } : undefined}>
            <Calendar size={15} style={{ display: 'inline', marginRight: 6 }} />
            Timeline
          </Link>
          <Link to="/family-tree" className={`nav-link ${isActive('/family-tree')}`} style={isMobile ? { width: '100%' } : undefined}>
            <GitFork size={15} style={{ display: 'inline', marginRight: 6 }} />
            Family Tree
          </Link>
          <Link to="/media" className={`nav-link ${isActive('/media')}`} style={isMobile ? { width: '100%' } : undefined}>
            <Image size={15} style={{ display: 'inline', marginRight: 6 }} />
            Photos & Videos
          </Link>
        </>
      )}
      {user?.role === 'admin' && (
        <Link to="/admin" className={`nav-link ${isActive('/admin')}`} style={isMobile ? { width: '100%' } : undefined}>
          <Settings size={15} style={{ display: 'inline', marginRight: 6 }} />
          Admin
        </Link>
      )}
    </>
  )

  return (
    <header
      style={{
        background: 'var(--color-surface)',
        borderBottom: '1px solid var(--color-border)',
        position: 'sticky',
        top: 40,
        zIndex: 50,
      }}
    >
      <nav
        style={{
          padding: '0 20px',
          height: 64,
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          maxWidth: 1440,
          margin: '0 auto',
        }}
      >
        {/* Logo */}
        <Link
          to="/"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            textDecoration: 'none',
            marginRight: 12,
            flexShrink: 0,
          }}
        >
          <div style={{
            width: 34,
            height: 34,
            borderRadius: 10,
            background: 'linear-gradient(135deg, var(--color-amber-500), var(--color-sepia))',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}>
            <AudioLines size={19} color="#ffffff" />
          </div>
          <span style={{ fontFamily: 'var(--font-serif)', fontSize: 20, fontWeight: 600, color: 'var(--color-text-primary)' }}>
            Echo<span style={{ color: 'var(--color-amber-400)' }}>Legacy</span>
          </span>
        </Link>

        {/* Desktop Nav links */}
        {isAuthenticated && (
          <div className="nav-desktop-links">
            {renderNavLinks(false)}
          </div>
        )}

        {/* Spacer */}
        <div style={{ flex: 1 }} />

        {/* Desktop Active Family Switcher */}
        {isAuthenticated && families.length > 0 && (
          <select
            aria-label="Active family space"
            className="input nav-desktop-right"
            style={{
              width: 'auto',
              minWidth: 130,
              maxWidth: 190,
              padding: '6px 12px',
              fontSize: 13,
              height: 34,
              background: 'var(--color-amber-100)',
              borderColor: 'rgba(77, 100, 61, 0.35)',
              color: 'var(--color-amber-600)',
              fontWeight: 600,
              marginRight: 4,
            }}
            value={activeFamilyId || families[0]?.id || ''}
            onChange={(e) => setActiveFamily(e.target.value)}
          >
            {families.map(f => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
        )}

        {/* Notifications Bell (visible on both mobile & desktop) */}
        {isAuthenticated && (
          <div style={{ position: 'relative', flexShrink: 0 }}>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setShowNotifs(!showNotifs)}
              aria-label="Notifications"
              style={{ position: 'relative', padding: '8px 10px' }}
            >
              <Bell size={17} />
              {unreadCount > 0 && (
                <span style={{
                  position: 'absolute',
                  top: 2,
                  right: 2,
                  background: '#ef4444',
                  color: '#fff',
                  borderRadius: 999,
                  fontSize: 10,
                  fontWeight: 700,
                  padding: '1px 5px',
                  lineHeight: 1.2,
                }}>
                  {unreadCount}
                </span>
              )}
            </button>

            {showNotifs && (
              <div
                className="glass"
                style={{
                  position: 'absolute',
                  right: 0,
                  top: 42,
                  width: 'min(320px, calc(100vw - 32px))',
                  maxHeight: 360,
                  overflowY: 'auto',
                  padding: 14,
                  zIndex: 100,
                  boxShadow: '0 12px 32px rgba(30, 39, 25, 0.16)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                  <span style={{ fontWeight: 600, fontSize: 13 }}>Notifications</span>
                  {unreadCount > 0 && (
                    <button className="btn btn-ghost btn-sm" style={{ fontSize: 11 }} onClick={handleMarkAllRead}>
                      Mark all read
                    </button>
                  )}
                </div>
                {notifs.length === 0 ? (
                  <div style={{ fontSize: 12, color: 'var(--color-text-muted)', padding: '12px 0' }}>No notifications yet.</div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {notifs.map(n => (
                      <div
                        key={n.id}
                        onClick={() => handleNotifClick(n)}
                        style={{
                          padding: '8px 10px',
                          borderRadius: 6,
                          cursor: 'pointer',
                          background: n.read_status ? 'var(--color-surface-2)' : 'rgba(77, 100, 61, 0.08)',
                          border: n.read_status ? '1px solid transparent' : '1px solid rgba(77, 100, 61, 0.25)',
                          fontSize: 12,
                        }}
                      >
                        <div style={{ color: 'var(--color-text-primary)', marginBottom: 4 }}>{n.message}</div>
                        <div style={{ fontSize: 10, color: 'var(--color-text-muted)' }}>
                          {n.created_at ? new Date(n.created_at).toLocaleString() : ''}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Desktop User / Auth */}
        {isAuthenticated ? (
          <div className="nav-desktop-right">
            <span style={{ fontSize: 13, color: 'var(--color-text-secondary)', whiteSpace: 'nowrap' }}>
              <User size={13} style={{ display: 'inline', marginRight: 4 }} />
              {user?.name}
            </span>
            <button className="btn btn-ghost btn-sm" onClick={handleLogout} aria-label="Log out">
              <LogOut size={14} />
              Log out
            </button>
          </div>
        ) : (
          <div className="nav-desktop-right">
            <Link to="/login" className="btn btn-ghost btn-sm">Log in</Link>
            <Link to="/register" className="btn btn-primary btn-sm">Get Started</Link>
          </div>
        )}

        {/* Mobile Menu Button */}
        <button
          type="button"
          className="btn btn-ghost btn-sm nav-mobile-toggle"
          onClick={() => setMobileMenuOpen(prev => !prev)}
          aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={mobileMenuOpen}
          style={{ padding: '8px 10px' }}
        >
          {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </nav>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div
          className="nav-mobile-drawer"
          style={{
            padding: '12px 20px 18px',
            borderTop: '1px solid var(--color-border)',
            background: 'var(--color-surface)',
          }}
        >
          {isAuthenticated ? (
            <>
              {families.length > 0 && (
                <div style={{ marginBottom: 6 }}>
                  <label style={{ display: 'block', fontSize: 11, color: 'var(--color-text-muted)', marginBottom: 4 }}>
                    Active Family Space
                  </label>
                  <select
                    aria-label="Mobile active family space"
                    className="input"
                    style={{
                      padding: '8px 12px',
                      fontSize: 14,
                      background: 'var(--color-amber-100)',
                      borderColor: 'rgba(77, 100, 61, 0.35)',
                      color: 'var(--color-amber-600)',
                      fontWeight: 600,
                    }}
                    value={activeFamilyId || families[0]?.id || ''}
                    onChange={(e) => setActiveFamily(e.target.value)}
                  >
                    {families.map(f => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {renderNavLinks(true)}
              </div>

              <div
                style={{
                  marginTop: 8,
                  paddingTop: 10,
                  borderTop: '1px solid var(--color-border)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <span style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
                  <User size={13} style={{ display: 'inline', marginRight: 5 }} />
                  {user?.name}
                </span>
                <button className="btn btn-secondary btn-sm" onClick={handleLogout}>
                  <LogOut size={14} />
                  Log out
                </button>
              </div>
            </>
          ) : (
            <div style={{ display: 'flex', gap: 10 }}>
              <Link to="/login" className="btn btn-secondary btn-sm" style={{ flex: 1 }}>Log in</Link>
              <Link to="/register" className="btn btn-primary btn-sm" style={{ flex: 1 }}>Get Started</Link>
            </div>
          )}
        </div>
      )}
    </header>
  )
}
