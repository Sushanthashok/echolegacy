import React from 'react'
import { Link } from 'react-router-dom'
import {
  Mic, Heart, Shield, Users, Sparkles, ArrowRight,
  Clock, FileText, GitFork, Image, Download, Lock,
  CheckCircle2, Volume2, BookOpen, Globe
} from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import { WatercolorBrush } from '../components/WatercolorBrush'

export const HomePage: React.FC = () => {
  const { isAuthenticated, user, families } = useAuthStore()

  const primaryCtaTo = isAuthenticated
    ? (families.length === 0 && user?.role !== 'admin'
        ? '/families'
        : (user?.role === 'storyteller' || families.length > 0 ? '/interview' : '/family-portal'))
    : '/register'

  return (
    <div style={{ width: '100%' }} className="page-enter">
      {/* ── 1. Hero Section ─────────────────────────────────────────────── */}
      <div style={{ maxWidth: 1120, width: '100%', margin: '0 auto', padding: '44px 24px 56px' }}>
        <section className="echo-hero-grid" style={{ marginBottom: 72 }}>
          {/* Left Column */}
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 20, flexWrap: 'wrap' }}>
              <img
                src="/logo.png"
                alt="EchoLegacy Logo"
                style={{
                  width: 68,
                  height: 68,
                  borderRadius: '50%',
                  objectFit: 'cover',
                  boxShadow: '0 8px 22px rgba(6, 51, 68, 0.18)',
                  flexShrink: 0,
                }}
              />
              <div style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 8,
                padding: '6px 15px',
                background: 'var(--color-amber-100)',
                border: '1px solid rgba(15, 94, 120, 0.24)',
                borderRadius: 999,
                fontSize: 13,
                color: 'var(--color-amber-500)',
                fontWeight: 600,
              }}>
                <Sparkles size={14} /> AI-Powered Oral History Preservation
              </div>
            </div>

            <h1 style={{
              fontSize: 'clamp(2.35rem, 4.8vw, 3.6rem)',
              fontWeight: 700,
              lineHeight: 1.12,
              marginBottom: 14,
              color: 'var(--color-text-primary)',
            }}>
              Keep Their Voice <br />
              <span className="gradient-text">Alive Forever.</span>
            </h1>
            <WatercolorBrush width={270} />

            <p style={{
              fontSize: 'clamp(1.04rem, 1.8vw, 1.18rem)',
              color: 'var(--color-text-secondary)',
              maxWidth: 560,
              margin: '16px 0 28px',
              lineHeight: 1.65,
            }}>
              EchoLegacy helps older family members share real life stories through gentle,
              voice-first conversations. Speak naturally — our AI listens, creates time-synced
              transcripts, builds timelines, and preserves every memory in a private family archive.
            </p>

            <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginBottom: 24 }}>
              {isAuthenticated ? (
                <Link to={primaryCtaTo} className="btn btn-primary btn-lg" id="cta-start">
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
                  <Link to="/login" className="btn btn-secondary btn-lg" id="cta-login">
                    Sign In
                  </Link>
                </>
              )}
              <a href="#how-it-works" className="btn btn-ghost btn-lg" style={{ color: 'var(--color-amber-400)' }}>
                See How It Works
              </a>
            </div>

            {/* Trust Micro-Badges */}
            <div style={{ display: 'flex', gap: 18, flexWrap: 'wrap', fontSize: 13, color: 'var(--color-text-muted)' }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <CheckCircle2 size={15} color="var(--color-amber-400)" /> Explicit Consent
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <Shield size={15} color="var(--color-amber-400)" /> Private Family Vaults
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <Users size={15} color="var(--color-amber-400)" /> Multi-Family Spaces
              </span>
            </div>
          </div>

          {/* Right Column: Live Story Showcase Card */}
          <div style={{ position: 'relative' }}>
            <div
              className="glass"
              style={{
                padding: 26,
                background: 'linear-gradient(155deg, rgba(255,255,255,0.96), rgba(231,244,248,0.88))',
                border: '1px solid var(--color-amber-200)',
                boxShadow: '0 20px 44px rgba(6, 51, 68, 0.10)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16, flexWrap: 'wrap', gap: 8 }}>
                <span className="tag tag-amber" style={{ fontWeight: 600, whiteSpace: 'nowrap' }}>
                  <Volume2 size={13} /> Featured Voice Memory
                </span>
                <span style={{ fontSize: 12, color: 'var(--color-text-muted)', fontWeight: 500 }}>
                  Nair Family · 1952
                </span>
              </div>

              <h3 style={{ fontSize: 21, marginBottom: 8 }}>Monsoon Memories</h3>
              <p style={{ fontSize: 13.5, color: 'var(--color-text-secondary)', fontStyle: 'italic', lineHeight: 1.6, marginBottom: 18 }}>
                "My grandmother would tell us stories about the old days, sitting on the veranda while the rain came down..."
              </p>

              {/* Static visual waveform card matching EchoLegacy player */}
              <div style={{
                background: '#ffffff',
                border: '1px solid var(--color-border)',
                borderRadius: 12,
                padding: '14px 16px',
                marginBottom: 16,
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 10 }}>
                  <div style={{
                    width: 36,
                    height: 36,
                    borderRadius: '50%',
                    background: 'linear-gradient(135deg, #063344, #0e6078)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#ffffff',
                    flexShrink: 0,
                  }}>
                    <Volume2 size={16} />
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-text-primary)' }}>
                      Parvati Nair — Original Spoken Audio
                    </div>
                    <div style={{ fontSize: 11.5, color: 'var(--color-text-muted)' }}>
                      Synced 5-segment transcript · Kerala Village
                    </div>
                  </div>
                  <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--color-amber-400)' }}>0:28</span>
                </div>

                {/* Decorative audio bars */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 3, height: 26 }} aria-hidden="true">
                  {[10, 18, 24, 14, 22, 16, 26, 20, 12, 24, 18, 14, 22, 26, 15, 19, 23, 12, 18, 20, 14, 24, 16, 11].map((h, idx) => (
                    <div
                      key={idx}
                      style={{
                        flex: 1,
                        height: h,
                        borderRadius: 2,
                        background: idx < 11 ? 'var(--color-amber-400)' : 'var(--color-amber-200)',
                      }}
                    />
                  ))}
                </div>
              </div>

              {/* Metadata chips */}
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
                <span className="tag tag-amber">Childhood</span>
                <span className="tag tag-blue">Kerala</span>
                <span className="tag tag-green">Photo Attached</span>
              </div>

              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                paddingTop: 12,
                borderTop: '1px solid var(--color-border)',
                fontSize: 12.5,
                color: 'var(--color-text-muted)',
              }}>
                <span>Preserved privately for your family</span>
                <Link to="/register" style={{ color: 'var(--color-amber-400)', fontWeight: 600, textDecoration: 'none' }}>
                  Start Recording →
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* ── 2. Why EchoLegacy (3×2 Feature Grid) ────────────────────────── */}
        <section style={{ marginBottom: 80 }}>
          <div style={{ textAlign: 'center', marginBottom: 40 }}>
            <span className="tag tag-amber" style={{ marginBottom: 12, fontWeight: 600 }}>Why EchoLegacy</span>
            <h2 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.35rem)', marginBottom: 10 }}>
              More than a recording. <span className="gradient-text">A living family archive.</span>
            </h2>
            <p style={{ color: 'var(--color-text-secondary)', maxWidth: 640, margin: '0 auto', fontSize: 15 }}>
              Every spoken session turns naturally into organized stories, interactive transcripts, timelines, and shared family albums.
            </p>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 290px), 1fr))',
            gap: 20,
          }}>
            {[
              {
                icon: Mic,
                bg: '#e7f4f8',
                color: '#08394a',
                title: 'Real Voice Preservation',
                desc: 'Captures their genuine voice, laughter, and cadence via one-tap mobile & laptop recording — never synthetic voice cloning.',
              },
              {
                icon: Sparkles,
                bg: '#fef5e7',
                color: '#a36b17',
                title: 'Gentle AI Conversations',
                desc: 'Context-aware AI asks one thoughtful follow-up question at a time to uncover who was there, where it happened, and why it mattered.',
              },
              {
                icon: FileText,
                bg: '#e9f7f2',
                color: '#0f6853',
                title: 'Time-Synced Transcripts',
                desc: 'Click any sentence in the transcript to jump directly to that second in the audio, with full editing rights for the storyteller.',
              },
              {
                icon: Clock,
                bg: '#eef4fc',
                color: '#254f85',
                title: 'Chronological Timeline & Tree',
                desc: 'Automatically maps stories onto a family timeline alongside milestones and links relatives in an interactive multi-generation tree.',
              },
              {
                icon: Image,
                bg: '#f3effc',
                color: '#573694',
                title: 'Private Family Photo Albums',
                desc: 'Attach heirloom photographs and videos directly to individual stories or browse your isolated family media gallery.',
              },
              {
                icon: Download,
                bg: '#fdf0f2',
                color: '#9c2c3d',
                title: 'Zero Lock-In ZIP Export',
                desc: 'Export any preserved story anytime as a standalone ZIP archive containing original audio, transcripts, and structured metadata.',
              },
            ].map((feat) => {
              const Icon = feat.icon
              return (
                <div key={feat.title} className="glass" style={{ padding: 24 }}>
                  <div style={{
                    width: 44,
                    height: 44,
                    borderRadius: 12,
                    background: feat.bg,
                    color: feat.color,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    marginBottom: 14,
                  }}>
                    <Icon size={22} />
                  </div>
                  <h3 style={{ fontSize: 18, marginBottom: 8 }}>{feat.title}</h3>
                  <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', lineHeight: 1.6 }}>
                    {feat.desc}
                  </p>
                </div>
              )
            })}
          </div>
        </section>

        {/* ── 3. How It Works (#how-it-works) ─────────────────────────────── */}
        <section id="how-it-works" style={{ marginBottom: 80, scrollMarginTop: 120 }}>
          <div style={{ textAlign: 'center', marginBottom: 40 }}>
            <span className="tag tag-amber" style={{ marginBottom: 12, fontWeight: 600 }}>How It Works</span>
            <h2 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.35rem)', marginBottom: 10 }}>
              Four simple steps to keep stories close
            </h2>
            <p style={{ color: 'var(--color-text-muted)', fontSize: 15, maxWidth: 600, margin: '0 auto' }}>
              Designed for older storytellers on any phone or laptop: clear prompts, big buttons, and zero clutter.
            </p>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 230px), 1fr))',
            gap: 18,
          }}>
            {[
              {
                step: '01',
                icon: Mic,
                title: 'Speak Naturally',
                desc: 'Grant consent once, pick a life chapter (Childhood, Family, Migration, Traditions), and tap Record.',
                tip: 'Mobile & Laptop ready',
              },
              {
                step: '02',
                icon: Sparkles,
                title: 'Answer Follow-Ups',
                desc: 'EchoLegacy listens and asks a warm follow-up question — or skip sensitive topics anytime.',
                tip: 'Read Aloud support',
              },
              {
                step: '03',
                icon: BookOpen,
                title: 'Review & Enrich',
                desc: 'Transcripts, summaries, themes, people, places, and timeline years are extracted for review.',
                tip: 'Storyteller edits first',
              },
              {
                step: '04',
                icon: GitFork,
                title: 'Share Privately',
                desc: 'Publish to all family, selected members, or private. Explore via Timeline, Tree, and Photos.',
                tip: 'Invite-code isolated',
              },
            ].map((item) => {
              const Icon = item.icon
              return (
                <div key={item.step} className="glass" style={{ padding: 24, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                      <div style={{
                        width: 40,
                        height: 40,
                        borderRadius: 10,
                        background: 'linear-gradient(135deg, #063344, #0d5369)',
                        color: '#ffffff',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                      }}>
                        <Icon size={19} />
                      </div>
                      <span className="echo-gold-num" style={{ fontFamily: 'var(--font-serif)', fontSize: 30, fontWeight: 700 }}>
                        {item.step}
                      </span>
                    </div>
                    <h3 style={{ fontSize: 18, marginBottom: 8 }}>{item.title}</h3>
                    <p style={{ fontSize: 13.5, color: 'var(--color-text-secondary)', lineHeight: 1.6, marginBottom: 16 }}>
                      {item.desc}
                    </p>
                  </div>
                  <div style={{
                    background: 'var(--color-amber-100)',
                    color: 'var(--color-amber-500)',
                    fontSize: 12,
                    fontWeight: 600,
                    padding: '6px 12px',
                    borderRadius: 8,
                    textAlign: 'center',
                  }}>
                    {item.tip}
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        {/* ── 4. Featured Family Stories (#family-stories) ──────────────────── */}
        <section id="family-stories" style={{ marginBottom: 80, scrollMarginTop: 120 }}>
          <div style={{ textAlign: 'center', marginBottom: 40 }}>
            <span className="tag tag-amber" style={{ marginBottom: 12, fontWeight: 600 }}>Real Heritage Moments</span>
            <h2 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.35rem)', marginBottom: 10 }}>
              Stories families preserve forever
            </h2>
            <p style={{ color: 'var(--color-text-secondary)', maxWidth: 640, margin: '0 auto', fontSize: 15 }}>
              From childhood monsoon afternoons to cross-continent journeys, families capture spoken audio, synced transcripts, timelines, and heirloom photos in one private vault.
            </p>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))',
            gap: 20,
            marginBottom: 24,
          }}>
            {[
              {
                family: 'Nair Family',
                place: 'Kerala & Mumbai',
                era: '1952 – 1978',
                quote: '"The smell of wet earth after the first rains — I can still feel it."',
                highlight: 'Monsoon Memories · The Printing Press · New City, Old Roots',
                bg: '#eef7fb',
                border: '#c7e3ee',
                avatarBg: '#0b5870',
                initial: 'N',
              },
              {
                family: 'Mehta Family',
                place: 'Ahmedabad & Chicago',
                era: '1958 – 1982',
                quote: '"Whenever a rival kite drifted loose, children raced down the narrow pol alleys cheering."',
                highlight: 'Courtyard Kites of Uttarayan · Two Suitcases to O\'Hare',
                bg: '#fdf8ec',
                border: '#eedcb4',
                avatarBg: '#b47822',
                initial: 'M',
              },
              {
                family: 'Rossi Family',
                place: 'Florence & Boston',
                era: '1954 – 1971',
                quote: '"When Boston Harbor emerged through silver autumn mist, the dock lanterns shone like constellations."',
                highlight: 'Olive Harvest in the Arno Hills · The Brick Oven on Hanover Street',
                bg: '#f2f1fc',
                border: '#d6d2f5',
                avatarBg: '#4c4694',
                initial: 'R',
              },
            ].map((fam) => (
              <div
                key={fam.family}
                style={{
                  background: fam.bg,
                  border: `1px solid ${fam.border}`,
                  borderRadius: 'var(--radius-lg)',
                  padding: 24,
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  gap: 14,
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }}>
                    <div style={{
                      width: 40,
                      height: 40,
                      borderRadius: '50%',
                      background: fam.avatarBg,
                      color: '#ffffff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontWeight: 700,
                      fontFamily: 'var(--font-serif)',
                    }}>
                      {fam.initial}
                    </div>
                    <div>
                      <div style={{ fontWeight: 700, fontSize: 16, color: 'var(--color-text-primary)' }}>{fam.family}</div>
                      <div style={{ fontSize: 12.5, color: 'var(--color-text-muted)', display: 'flex', alignItems: 'center', gap: 5 }}>
                        <Globe size={12} /> {fam.place} · {fam.era}
                      </div>
                    </div>
                  </div>
                  <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', fontStyle: 'italic', lineHeight: 1.6 }}>
                    {fam.quote}
                  </p>
                </div>

                <div style={{
                  background: 'rgba(255,255,255,0.78)',
                  borderRadius: 10,
                  padding: '9px 12px',
                  fontSize: 12.5,
                  fontWeight: 500,
                  color: 'var(--color-text-primary)',
                }}>
                  {fam.highlight}
                </div>
              </div>
            ))}
          </div>

          {/* Summary Strip */}
          <div style={{
            background: 'linear-gradient(90deg, #e7f4f8, #ffffff, #e7f4f8)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-lg)',
            padding: '20px 24px',
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
            gap: 16,
            textAlign: 'center',
          }}>
            {[
              { val: 'Multi-Family', lbl: 'Private Isolated Vaults' },
              { val: 'Audio + Sync', lbl: 'Word & Sentence Captions' },
              { val: 'Timeline + Tree', lbl: 'Generational Context' },
              { val: 'ZIP Export', lbl: 'Portable Story Backup' },
            ].map((s) => (
              <div key={s.val}>
                <div style={{ fontFamily: 'var(--font-serif)', fontSize: 18, fontWeight: 700, color: 'var(--color-amber-500)' }}>
                  {s.val}
                </div>
                <div style={{ fontSize: 12.5, color: 'var(--color-text-muted)' }}>{s.lbl}</div>
              </div>
            ))}
          </div>
        </section>

        {/* ── 5. Dark Slate Band: Elder Accessibility & Family Governance ──── */}
        <section className="echo-dark-band" style={{ marginBottom: 80 }}>
          <div className="echo-hero-grid">
            <div>
              <span style={{
                display: 'inline-block',
                padding: '5px 14px',
                borderRadius: 999,
                background: 'rgba(255,255,255,0.12)',
                border: '1px solid rgba(255,255,255,0.22)',
                fontSize: 12,
                fontWeight: 600,
                color: '#bfe8f5',
                marginBottom: 14,
              }}>
                Built for Elders &amp; Families
              </span>

              <h2 style={{ fontSize: 'clamp(1.7rem, 3vw, 2.3rem)', color: '#ffffff', marginBottom: 14 }}>
                Effortless for grandparents. <br />
                <span style={{ color: '#67d1eb' }}>Organized for every generation.</span>
              </h2>
              <p style={{ color: 'rgba(255,255,255,0.78)', fontSize: 15, lineHeight: 1.65, marginBottom: 20 }}>
                Whether sharing from a mobile phone or revisiting memories on a laptop, every detail prioritizes comfort, clarity, and storyteller control.
              </p>

              <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: 10, fontSize: 14, color: 'rgba(255,255,255,0.9)' }}>
                {[
                  'One-click Large Text & High Contrast accessibility bar on every screen',
                  'Read Question Aloud voice prompt for effortless hands-free listening',
                  'Skip sensitive questions anytime without losing story progress',
                  'Family admins & moderators can curate, restore, and invite relatives safely',
                ].map((pt) => (
                  <li key={pt} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <CheckCircle2 size={16} color="#5eead4" style={{ flexShrink: 0 }} />
                    <span>{pt}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div style={{
                background: 'rgba(255,255,255,0.08)',
                border: '1px solid rgba(255,255,255,0.14)',
                borderRadius: 16,
                padding: 20,
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
                  <div style={{ width: 32, height: 32, borderRadius: '50%', background: '#0ea5e9', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 14 }}>
                    P
                  </div>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14, color: '#ffffff' }}>Storyteller Control First</div>
                    <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.65)' }}>Private · Selected Family · All Family</div>
                  </div>
                </div>
                <p style={{ fontSize: 13.5, color: 'rgba(255,255,255,0.82)', lineHeight: 1.55 }}>
                  Storytellers choose who reads each memory and can edit transcript words, names, and dates anytime.
                </p>
              </div>

              <div style={{
                background: 'rgba(255,255,255,0.08)',
                border: '1px solid rgba(255,255,255,0.14)',
                borderRadius: 16,
                padding: 20,
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
                  <div style={{ width: 32, height: 32, borderRadius: '50%', background: '#d49a45', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 14 }}>
                    F
                  </div>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14, color: '#ffffff' }}>Strict Family Isolation</div>
                    <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.65)' }}>Invite-code membership &amp; role governance</div>
                  </div>
                </div>
                <p style={{ fontSize: 13.5, color: 'rgba(255,255,255,0.82)', lineHeight: 1.55 }}>
                  Stories, audio streams, photo albums, timelines, and family trees stay strictly isolated inside each family space.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ── 6. Trust & Privacy Foundation (#privacy) ────────────────────── */}
        <section id="privacy" style={{ marginBottom: 80, scrollMarginTop: 120, textAlign: 'center' }}>
          <div style={{
            width: 52,
            height: 52,
            borderRadius: 14,
            background: 'linear-gradient(135deg, #063344, #0d5369)',
            color: '#ffffff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            margin: '0 auto 16px',
          }}>
            <Lock size={24} />
          </div>

          <h2 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.35rem)', marginBottom: 10 }}>
            Your trust is our foundation
          </h2>
          <p style={{ color: 'var(--color-text-secondary)', maxWidth: 640, margin: '0 auto 28px', fontSize: 15 }}>
            Family histories are deeply personal. EchoLegacy enforces consent, private object storage, and per-family authorization on every request.
          </p>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 240px), 1fr))',
            gap: 16,
            marginBottom: 24,
            textAlign: 'left',
          }}>
            {[
              {
                icon: Heart,
                title: '100% Authentic Voices',
                desc: 'We preserve the storyteller\'s own voice recording intact — never synthetic voice deepfakes.',
              },
              {
                icon: Shield,
                title: 'Explicit Consent Logged',
                desc: 'Every interview starts with recorded consent and clear ownership before the mic turns on.',
              },
              {
                icon: Users,
                title: 'Scoped Media Access',
                desc: 'Audio & photos stream via short-lived scoped tokens verified against active family membership.',
              },
            ].map((pill) => {
              const Icon = pill.icon
              return (
                <div
                  key={pill.title}
                  style={{
                    background: 'var(--color-amber-100)',
                    border: '1px solid var(--color-amber-200)',
                    borderRadius: 'var(--radius-md)',
                    padding: 20,
                    display: 'flex',
                    gap: 12,
                  }}
                >
                  <Icon size={22} color="var(--color-amber-500)" style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <h4 style={{ fontSize: 15.5, fontFamily: 'var(--font-sans)', fontWeight: 700, marginBottom: 4 }}>{pill.title}</h4>
                    <p style={{ fontSize: 13.5, color: 'var(--color-text-secondary)', lineHeight: 1.55 }}>{pill.desc}</p>
                  </div>
                </div>
              )
            })}
          </div>

          <div style={{ fontSize: 11.5, letterSpacing: '0.12em', fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 12 }}>
            SECURITY &amp; ARCHITECTURE
          </div>
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
            gap: 10,
          }}>
            {[
              'JWT + Refresh Tokens',
              'Private S3 Vault',
              'Magic-Byte Upload Guard',
              'HTTPS + CSP Headers',
              'Audit Trail Logging',
              'One-Click ZIP Export',
            ].map((badge) => (
              <div key={badge} className="glass" style={{ padding: '10px 12px', fontSize: 12.5, fontWeight: 600, color: 'var(--color-amber-500)' }}>
                {badge}
              </div>
            ))}
          </div>
        </section>

        {/* ── 7. Final Deep-Teal CTA Banner ───────────────────────────────── */}
        <section className="echo-cta-band" style={{ marginBottom: 56 }}>
          <h2 style={{ fontSize: 'clamp(1.8rem, 3.5vw, 2.5rem)', color: '#ffffff', marginBottom: 12 }}>
            Their story deserves to be heard forever.
          </h2>
          <p style={{ color: 'rgba(255,255,255,0.85)', fontSize: 16, maxWidth: 560, margin: '0 auto 28px' }}>
            Start preserving your family's cherished stories, voices, and photographs in your own private archive today.
          </p>
          <div style={{ display: 'flex', gap: 14, justifyContent: 'center', flexWrap: 'wrap' }}>
            <Link
              to={primaryCtaTo}
              className="btn btn-lg"
              style={{
                background: '#ffffff',
                color: '#063344',
                fontWeight: 700,
                boxShadow: '0 10px 26px rgba(0,0,0,0.2)',
                maxWidth: '100%',
                whiteSpace: 'normal',
                textAlign: 'center',
              }}
            >
              <Mic size={19} />
              {isAuthenticated ? 'Open Your Archive' : 'Create Your Family Archive'}
              <ArrowRight size={18} />
            </Link>
            {!isAuthenticated && (
              <Link
                to="/login"
                className="btn btn-lg"
                style={{
                  background: 'rgba(255,255,255,0.12)',
                  color: '#ffffff',
                  border: '1px solid rgba(255,255,255,0.32)',
                }}
              >
                Sign In
              </Link>
            )}
          </div>
        </section>
      </div>

      {/* ── 8. Clean Dark-Slate Footer ────────────────────────────────────── */}
      <footer style={{
        background: '#071e27',
        color: 'rgba(255,255,255,0.78)',
        padding: '40px 24px',
        marginTop: 12,
      }}>
        <div style={{
          maxWidth: 1120,
          margin: '0 auto',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 20,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <img
              src="/logo.png"
              alt="EchoLegacy"
              style={{ width: 38, height: 38, borderRadius: '50%', objectFit: 'cover' }}
            />
            <div>
              <div style={{ fontFamily: 'var(--font-serif)', fontWeight: 700, fontSize: 17, color: '#ffffff' }}>
                EchoLegacy
              </div>
              <div style={{ fontSize: 12.5, color: 'rgba(255,255,255,0.62)' }}>
                Preserving family voices with consent, clarity, and care.
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', gap: 20, flexWrap: 'wrap', fontSize: 13.5 }}>
            <a href="#how-it-works" style={{ color: 'rgba(255,255,255,0.82)', textDecoration: 'none' }}>How It Works</a>
            <a href="#family-stories" style={{ color: 'rgba(255,255,255,0.82)', textDecoration: 'none' }}>Family Stories</a>
            <a href="#privacy" style={{ color: 'rgba(255,255,255,0.82)', textDecoration: 'none' }}>Privacy &amp; Security</a>
            <Link to="/login" style={{ color: 'rgba(255,255,255,0.82)', textDecoration: 'none' }}>Sign In</Link>
            <Link to="/register" style={{ color: '#67d1eb', fontWeight: 600, textDecoration: 'none' }}>Get Started</Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
