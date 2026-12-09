import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Volume2, SkipForward, CheckCircle, ArrowRight,
  ShieldCheck, Sparkles, AlertCircle, RefreshCw, StopCircle
} from 'lucide-react'
import { sessionsApi, type Session } from '../api/sessions'
import { useAudioRecorder } from '../hooks/useAudioRecorder'
import { AudioRecorder } from '../components/AudioRecorder'

const LIFE_STAGES = [
  { id: 'childhood', name: 'Childhood & Growing Up', desc: 'Share an early memory or childhood story, then answer follow-up questions' },
  { id: 'family', name: 'Family & Roots', desc: 'Share a story about your parents, family, or ancestors' },
  { id: 'work', name: 'Work & Calling', desc: 'Share a story from your first job, craft, or career' },
  { id: 'migration', name: 'Journeys & Moving', desc: 'Share a story about traveling, moving, or adapting to a new place' },
  { id: 'traditions', name: 'Traditions & Celebrations', desc: 'Share a story about a festival, family recipe, or ritual' },
  { id: 'lessons', name: 'Life Wisdom & Lessons', desc: 'Share a pivotal life experience and the wisdom you learned' },
]

export const InterviewPage: React.FC = () => {
  const navigate = useNavigate()

  // Session state
  const [session, setSession] = useState<Session | null>(null)
  const [selectedStage, setSelectedStage] = useState('childhood')
  const [currentQuestion, setCurrentQuestion] = useState<string>('')
  const [step, setStep] = useState<'stage' | 'consent' | 'interview' | 'done'>('stage')

  // UI state
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSpeakingQuestion, setIsSpeakingQuestion] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [transcriptPreview, setTranscriptPreview] = useState<string | null>(null)
  const [answerCount, setAnswerCount] = useState(0)

  // Voice recorder hook
  const {
    state: recState,
    analyserData,
    durationMs,
    start: startRecording,
    pause: pauseRecording,
    resume: resumeRecording,
    stop: stopRecording,
    reset: resetRecording,
  } = useAudioRecorder()

  // Text to speech for elderly friendly reading
  const speakQuestion = (text: string) => {
    try {
      if (!('speechSynthesis' in window)) return
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.rate = 0.9 // slightly gentler rate
      utterance.pitch = 1.0
      utterance.onstart = () => setIsSpeakingQuestion(true)
      utterance.onend = () => setIsSpeakingQuestion(false)
      utterance.onerror = () => setIsSpeakingQuestion(false)
      window.speechSynthesis.speak(utterance)
    } catch {
      setIsSpeakingQuestion(false)
    }
  }

  const handleStartRecording = async () => {
    setError(null)
    try {
      await startRecording()
    } catch (err: any) {
      setError(
        err?.message?.includes('Permission') || err?.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Please allow microphone access in your browser settings.'
          : 'Could not start microphone recording on this device. Please ensure microphone access is enabled.'
      )
    }
  }

  // Step 1: Start session
  const handleStartSession = async () => {
    setError(null)
    setIsSubmitting(true)
    try {
      const res = await sessionsApi.create({
        life_stage: selectedStage,
        permission: 'all_family',
      })
      setSession(res.data)
      setStep('consent')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to initialize session. Please check connection.')
    } finally {
      setIsSubmitting(false)
    }
  }

  // Step 2: Record explicit consent
  const handleGrantConsent = async () => {
    if (!session) return
    setError(null)
    setIsSubmitting(true)
    try {
      const res = await sessionsApi.consent(session.id)
      setCurrentQuestion(res.data.first_question)
      setStep('interview')
      speakQuestion(res.data.first_question)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not record consent.')
    } finally {
      setIsSubmitting(false)
    }
  }

  // Step 3: Handle recording finish and submit
  const handleStopAndSubmit = async () => {
    if (!session) return
    const blob = await stopRecording()
    if (!blob || blob.size === 0) {
      setError('No audio was captured. Please tap Record, speak clearly, and tap Stop again.')
      resetRecording()
      return
    }

    setIsSubmitting(true)
    setError(null)
    try {
      const res = await sessionsApi.answer(session.id, currentQuestion, blob)
      setTranscriptPreview(res.data.transcript)
      setAnswerCount(prev => prev + 1)

      if (res.data.next_question) {
        setCurrentQuestion(res.data.next_question)
        speakQuestion(res.data.next_question)
      } else {
        // AI determined story is complete or concluded
        await handleCompleteStory()
      }
      resetRecording()
    } catch (err: any) {
      if (err?.code === 'ECONNABORTED') {
        setError('Processing took longer than expected on mobile. Your voice may already be saved — tap "Finish & Review Story" or try again.')
      } else {
        setError(err.response?.data?.detail || 'Failed to transcribe audio. You may try again.')
      }
      resetRecording()
    } finally {
      setIsSubmitting(false)
    }
  }

  // Skip question
  const handleSkipQuestion = async () => {
    if (!session) return
    setIsSubmitting(true)
    try {
      const res = await sessionsApi.skip(session.id)
      setCurrentQuestion(res.data.next_question)
      speakQuestion(res.data.next_question)
      resetRecording()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not skip question.')
    } finally {
      setIsSubmitting(false)
    }
  }

  // Complete and enrich story
  const handleCompleteStory = async () => {
    if (!session) return
    setIsSubmitting(true)
    try {
      const res = await sessionsApi.complete(session.id)
      setStep('done')
      // Redirect to story detail page for review
      setTimeout(() => {
        navigate(`/stories/${res.data.story_id}`)
      }, 1500)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not finalize story.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div style={{ maxWidth: 760, width: '100%', margin: '0 auto', padding: '44px 24px' }} className="page-enter">
      {error && (
        <div style={{
          background: 'rgba(239, 68, 68, 0.1)',
          border: '1px solid rgba(239, 68, 68, 0.3)',
          borderRadius: 'var(--radius-md)',
          padding: '12px 16px',
          marginBottom: 24,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          color: '#ef4444',
        }}>
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* ── STEP 1: Select Life Stage ───────────────────────────────────── */}
      {step === 'stage' && (
        <div>
          <div style={{ textAlign: 'center', marginBottom: 32 }}>
            <h1 style={{ fontSize: 28, marginBottom: 8 }}>What part of your life shall we explore?</h1>
            <p style={{ color: 'var(--color-text-secondary)', fontSize: 16 }}>
              Choose a theme to begin. You can share stories from any era or life chapter.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 250px), 1fr))', gap: 14 }}>
            {LIFE_STAGES.map((s) => (
              <button
                key={s.id}
                type="button"
                className={`glass ${selectedStage === s.id ? 'glass-amber' : ''}`}
                style={{
                  padding: 20,
                  textAlign: 'left',
                  cursor: 'pointer',
                  border: selectedStage === s.id ? '2px solid var(--color-amber-500)' : '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-lg)',
                  transition: 'var(--transition)',
                }}
                onClick={() => setSelectedStage(s.id)}
              >
                <div style={{ fontSize: 18, fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: 6 }}>
                  {s.name}
                </div>
                <div style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
                  {s.desc}
                </div>
              </button>
            ))}
          </div>

          <div style={{ textAlign: 'center', marginTop: 36 }}>
            <button
              className="btn btn-primary btn-lg"
              onClick={handleStartSession}
              disabled={isSubmitting}
              id="start-session-btn"
            >
              <span>Continue to Consent</span>
              <ArrowRight size={18} />
            </button>
          </div>
        </div>
      )}

      {/* ── STEP 2: Consent Prompt ────────────────────────────────────── */}
      {step === 'consent' && (
        <div className="glass" style={{ padding: 40, textAlign: 'center' }}>
          <div style={{
            width: 60,
            height: 60,
            borderRadius: '50%',
            background: 'var(--color-amber-100)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            margin: '0 auto 20px',
          }}>
            <ShieldCheck size={32} color="var(--color-amber-400)" />
          </div>

          <h1 style={{ fontSize: 26, marginBottom: 12 }}>Recording Consent & Ownership</h1>

          <div style={{
            background: 'var(--color-surface-2)',
            borderRadius: 'var(--radius-md)',
            padding: 20,
            textAlign: 'left',
            margin: '24px 0',
            fontSize: 14,
            lineHeight: 1.7,
            color: 'var(--color-text-secondary)',
          }}>
            <p style={{ marginBottom: 10 }}>
              Before we begin, we want to confirm that:
            </p>
            <ul style={{ paddingLeft: 20, display: 'flex', flexDirection: 'column', gap: 6 }}>
              <li><strong>You own your story:</strong> You have full rights to your audio, words, and memories.</li>
              <li><strong>You control who listens:</strong> You can keep it private or share it with selected family.</li>
              <li><strong>You can stop anytime:</strong> You may skip questions, take breaks, or delete recordings at will.</li>
              <li><strong>Editable transcript:</strong> You will review and edit everything before anyone else sees it.</li>
            </ul>
          </div>

          <p style={{ fontSize: 15, color: 'var(--color-amber-200)', marginBottom: 28 }}>
            Do you agree to record your voice for this family oral history session?
          </p>

          <div style={{ display: 'flex', gap: 16, justifyContent: 'center' }}>
            <button
              className="btn btn-secondary"
              onClick={() => setStep('stage')}
            >
              Back
            </button>
            <button
              className="btn btn-primary btn-lg"
              onClick={handleGrantConsent}
              disabled={isSubmitting}
              id="grant-consent-btn"
            >
              <CheckCircle size={18} />
              <span>I Agree & Begin Speaking</span>
            </button>
          </div>
        </div>
      )}

      {/* ── STEP 3: Voice Interview Screen ────────────────────────────── */}
      {step === 'interview' && (
        <div>
          {/* Top meta bar */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 24,
            fontSize: 13,
            color: 'var(--color-text-muted)',
          }}>
            <span style={{ textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-amber-400)' }}>
              {LIFE_STAGES.find(s => s.id === selectedStage)?.name || 'Interview Session'}
            </span>
            <span>{answerCount} {answerCount === 1 ? 'response' : 'responses'} recorded</span>
          </div>

          {/* Prompt card */}
          <div className="glass-amber" style={{ padding: '36px 32px', textAlign: 'center', marginBottom: 32 }}>
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              fontSize: 12,
              color: 'var(--color-amber-400)',
              marginBottom: 12,
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
            }}>
              <Sparkles size={13} /> {answerCount === 0 ? 'Step 1: Share Your Story' : `Follow-Up Question ${answerCount} of 10`}
            </div>

            <h2 style={{
              fontSize: 'clamp(1.4rem, 3vw, 1.9rem)',
              lineHeight: 1.4,
              color: 'var(--color-text-primary)',
              marginBottom: 12,
              fontFamily: 'var(--font-serif)',
            }}>
              "{currentQuestion}"
            </h2>

            {answerCount === 0 && (
              <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 20 }}>
                Speak freely and take all the time you need. Once you finish, the AI will ask gentle follow-up questions to capture who was there and when it happened.
              </p>
            )}

            <button
              className="btn btn-ghost btn-sm"
              onClick={() => speakQuestion(currentQuestion)}
              disabled={isSpeakingQuestion}
              aria-label="Read question aloud"
              title="Listen to this question"
              style={{ margin: '0 auto' }}
            >
              <Volume2 size={16} />
              <span>{isSpeakingQuestion ? 'Reading aloud…' : 'Read question to me'}</span>
            </button>
          </div>

          {/* Voice recorder */}
          <div className="glass" style={{ padding: '36px 24px', marginBottom: 24 }}>
            <AudioRecorder
              state={recState}
              analyserData={analyserData}
              durationMs={durationMs}
              onStart={handleStartRecording}
              onPause={pauseRecording}
              onResume={resumeRecording}
              onStop={handleStopAndSubmit}
              onReset={resetRecording}
              disabled={isSubmitting}
            />

            {isSubmitting && (
              <div style={{
                textAlign: 'center',
                marginTop: 20,
                color: 'var(--color-amber-400)',
                fontSize: 14,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 8,
              }}>
                <RefreshCw size={16} className="animate-spin" />
                <span>Transcribing your audio and preparing next thought…</span>
              </div>
            )}
          </div>

          {/* Action buttons (Skip / End session) */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <button
              className="btn btn-ghost"
              onClick={handleSkipQuestion}
              disabled={isSubmitting || recState === 'recording'}
              title="Skip this question and move to another topic"
            >
              <SkipForward size={16} />
              <span>Skip Question</span>
            </button>

            <button
              className="btn btn-secondary"
              onClick={handleCompleteStory}
              disabled={isSubmitting || recState === 'recording'}
            >
              <StopCircle size={16} />
              <span>Finish & Review Story</span>
            </button>
          </div>

          {/* Latest transcript preview */}
          {transcriptPreview && (
            <div className="glass" style={{ padding: 20, marginTop: 24 }}>
              <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginBottom: 6 }}>
                Last Answer Transcribed:
              </div>
              <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', fontStyle: 'italic' }}>
                "{transcriptPreview}"
              </p>
            </div>
          )}
        </div>
      )}

      {/* ── STEP 4: Completed / Finalizing ────────────────────────────── */}
      {step === 'done' && (
        <div className="glass" style={{ padding: 48, textAlign: 'center' }}>
          <CheckCircle size={48} color="var(--color-amber-400)" style={{ margin: '0 auto 16px' }} />
          <h2 style={{ fontSize: 24, marginBottom: 8 }}>Story Preserved!</h2>
          <p style={{ color: 'var(--color-text-secondary)' }}>
            Taking you to the story studio to review transcripts and enrich tags…
          </p>
        </div>
      )}
    </div>
  )
}
