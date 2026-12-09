import React from 'react'
import { Link } from 'react-router-dom'
import { Mic, Heart, Shield, Users, Sparkles, ArrowRight } from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import { WatercolorBrush } from '../components/WatercolorBrush'

export const HomePage: React.FC = () => {
  const { isAuthenticated, user, families } = useAuthStore()

  return (
    <div style={{ maxWidth: 1040, width: '100%', margin: '0 auto', padding: '56px 24px' }} className="page-enter">
      {/* Hero */}
      <section style={{ textAlign: 'center', marginBottom: 64 }}>
        <div style={{ marginBottom: 18 }}>
          <img
            src="/logo.png"
            alt="EchoLegacy Logo"
            style={{
              width: 92,
              height: 92,
              borderRadius: '50%',
              objectFit: 'cover',
              margin: '0 auto',
              display: 'block',
              boxShadow: '0 8px 24px rgba(43, 62, 31, 0.14)',
            }}
          />
        </div>
        <div style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 8,
          padding: '6px 16px',
          background: 'var(--color-amber-100)',
          border: '1px solid rgba(77, 100, 61, 0.25)',
          borderRadius: 999,
          fontSize: 13,
          color: 'var(--color-amber-600)',
          marginBottom: 24,
          fontWeight: 500,
        }}>
          <Sparkles size={14} /> AI-Powered Oral History Preservation
        </div>

        <h1 style={{
          fontSize: 'clamp(2.4rem, 5vw, 3.8rem)',
          fontWeight: 700,
          lineHeight: 1.15,
          marginBottom: 20,
          color: 'var(--color-text-primary)',
        }}>
          Every Family Story <br />
          <span className="gradient-text">Deserves to Live Forever.</span>
        </h1>
        <WatercolorBrush width={290} centered />

        <p style={{
          fontSize: 'clamp(1.1rem, 2vw, 1.25rem)',
          color: 'var(--color-text-secondary)',
          maxWidth: 680,
          margin: '0 auto 36px',
          lineHeight: 1.6,
        }}>
          EchoLegacy helps older family members share life stories through gentle,
          voice-first conversations. Speak naturally — our AI listens, transcribes,
          enriches, and preserves every memory for generations to come.
        </p>

        <div style={{ display: 'flex', gap: 16, justifyContent: 'center', flexWrap: 'wrap' }}>
          {isAuthenticated ? (
            <Link
              to={families.length === 0 && user?.role !== 'admin' ? '/families' : (user?.role === 'storyteller' || families.length > 0 ? '/interview' : '/family-portal')}
              className="btn btn-primary btn-lg"
              id="cta-start"
            >
              <Mic size={20} />
              {families.length === 0 && user?.role !== 'admin' ? 'Create or Join a Family' : 'Start a Story Session'}
              <ArrowRight size={18} />
            </Link>
          ) : (
            <>
              <Link to="/register" className="btn btn-primary btn-lg" id="cta-get-started">
                <Mic size={20} />
                Start Preserving Stories
                <ArrowRight size={18} />
              </Link>
              <Link to="/login" className="btn btn-secondary btn-lg" id="cta-demo-login">
                Explore Demo Archive
              </Link>
            </>
          )}
        </div>
      </section>

      {/* The 5-Step Pipeline */}
      <section style={{ marginBottom: 72 }}>
        <h2 style={{ textAlign: 'center', fontSize: 26, marginBottom: 12 }}>
          How EchoLegacy Works
        </h2>
        <p style={{ textAlign: 'center', color: 'var(--color-text-muted)', marginBottom: 40, fontSize: 15 }}>
          Designed specifically for elders: large buttons, respectful prompts, and absolute privacy control.
        </p>

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 16,
        }}>
          {[
            { step: '01', title: 'Speak', desc: 'One-button recording. Speak freely at your own relaxed pace.' },
            { step: '02', title: 'Probe', desc: 'Gentle, context-aware AI asks thoughtful follow-up questions.' },
            { step: '03', title: 'Transcribe', desc: 'Local speech-to-text with word timestamps and storyteller edits.' },
            { step: '04', title: 'Enrich', desc: 'Extracts people, places, eras, themes, and summaries with review.' },
            { step: '05', title: 'Revisit', desc: 'Family portal with keyword search, synced audio playback, and export.' },
          ].map((item) => (
            <div key={item.step} className="glass" style={{ padding: 20 }}>
              <div style={{
                fontFamily: 'var(--font-serif)',
                fontSize: 28,
                color: 'var(--color-amber-400)',
                fontWeight: 700,
                marginBottom: 8,
              }}>
                {item.step}
              </div>
              <h3 style={{ fontSize: 16, marginBottom: 6 }}>{item.title}</h3>
              <p style={{ fontSize: 13, color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Core Principles */}
      <section style={{
        background: 'var(--color-surface-2)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-xl)',
        padding: '36px 32px',
      }}>
        <h2 style={{ fontSize: 22, marginBottom: 20, textAlign: 'center' }}>
          Our Sacred Promise
        </h2>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 240px), 1fr))',
          gap: 24,
        }}>
          <div style={{ display: 'flex', gap: 14 }}>
            <Heart size={24} color="var(--color-amber-400)" style={{ flexShrink: 0, marginTop: 4 }} />
            <div>
              <h4 style={{ fontSize: 16, marginBottom: 4, fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Never Replaces the Voice</h4>
              <p style={{ fontSize: 14, color: 'var(--color-text-secondary)' }}>
                AI is solely a conversational guide and archivist. The storyteller's original voice, words, and pacing are always preserved intact.
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 14 }}>
            <Shield size={24} color="var(--color-amber-400)" style={{ flexShrink: 0, marginTop: 4 }} />
            <div>
              <h4 style={{ fontSize: 16, marginBottom: 4, fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Total Privacy & Consent</h4>
              <p style={{ fontSize: 14, color: 'var(--color-text-secondary)' }}>
                Explicit consent is recorded before every session. Storytellers decide visibility: private, selected members, or all family.
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 14 }}>
            <Users size={24} color="var(--color-amber-400)" style={{ flexShrink: 0, marginTop: 4 }} />
            <div>
              <h4 style={{ fontSize: 16, marginBottom: 4, fontFamily: 'var(--font-sans)', fontWeight: 600 }}>Zero Subscription Lock-in</h4>
              <p style={{ fontSize: 14, color: 'var(--color-text-secondary)' }}>
                Export your family's heritage anytime as a standalone ZIP containing original audio, transcripts, and metadata JSON.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
