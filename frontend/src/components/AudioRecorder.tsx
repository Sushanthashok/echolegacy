import React from 'react'
import { Mic, Pause, Play, Square } from 'lucide-react'

interface WaveformProps {
  analyserData: Uint8Array | null
  isRecording: boolean
}

export const Waveform: React.FC<WaveformProps> = ({ analyserData, isRecording }) => {
  const bars = 20
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 3,
        height: 48,
        padding: '0 8px',
      }}
      aria-hidden="true"
    >
      {Array.from({ length: bars }, (_, i) => {
        const val = analyserData ? (analyserData[Math.floor(i * analyserData.length / bars)] || 0) : 0
        const height = isRecording ? Math.max(4, (val / 255) * 44) : 4
        return (
          <div
            key={i}
            className="waveform-bar"
            style={{
              height,
              opacity: isRecording ? 0.8 + (val / 255) * 0.2 : 0.3,
              transition: 'height 100ms ease, opacity 100ms ease',
            }}
          />
        )
      })}
    </div>
  )
}

interface AudioRecorderProps {
  state: 'idle' | 'recording' | 'paused' | 'stopped'
  analyserData: Uint8Array | null
  durationMs: number
  onStart: () => void
  onPause: () => void
  onResume: () => void
  onStop: () => void
  onReset: () => void
  disabled?: boolean
}

function formatDuration(ms: number): string {
  const s = Math.floor(ms / 1000)
  const m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}`
}

export const AudioRecorder: React.FC<AudioRecorderProps> = ({
  state, analyserData, durationMs,
  onStart, onPause, onResume, onStop, onReset, disabled,
}) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16 }}>
      {/* Waveform */}
      <div className="glass" style={{ padding: '12px 24px', borderRadius: 999 }}>
        <Waveform analyserData={analyserData} isRecording={state === 'recording'} />
      </div>

      {/* Duration */}
      <div style={{
        fontSize: 28,
        fontFamily: 'var(--font-serif)',
        color: state === 'recording' ? 'var(--color-amber-400)' : 'var(--color-text-muted)',
        letterSpacing: '0.05em',
        fontVariantNumeric: 'tabular-nums',
        minWidth: 60,
        textAlign: 'center',
      }}>
        {formatDuration(durationMs)}
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        {state === 'idle' && (
          <button
            className={`btn-record ${disabled ? '' : ''}`}
            onClick={onStart}
            disabled={disabled}
            aria-label="Start recording"
            title="Start recording"
          >
            <Mic size={30} color="white" />
          </button>
        )}

        {state === 'recording' && (
          <>
            <button className="btn btn-secondary" onClick={onPause} aria-label="Pause recording">
              <Pause size={18} />
              Pause
            </button>
            <button
              className="btn-record recording"
              onClick={onStop}
              aria-label="Stop recording"
              title="Stop and submit"
            >
              <Square size={28} color="white" fill="white" />
            </button>
          </>
        )}

        {state === 'paused' && (
          <>
            <button className="btn btn-secondary" onClick={onResume} aria-label="Resume recording">
              <Play size={18} />
              Resume
            </button>
            <button className="btn btn-primary" onClick={onStop} aria-label="Finish recording">
              <Square size={16} />
              Finish
            </button>
          </>
        )}

        {state === 'stopped' && (
          <button className="btn btn-ghost" onClick={onReset} aria-label="Record again">
            <Mic size={16} />
            Record Again
          </button>
        )}
      </div>

      {/* Status label */}
      <p style={{
        fontSize: 13,
        color: 'var(--color-text-muted)',
        textAlign: 'center',
      }}>
        {state === 'idle' && 'Press the button to start recording your answer'}
        {state === 'recording' && 'Recording… speak naturally at your own pace'}
        {state === 'paused' && 'Recording paused — press Resume to continue'}
        {state === 'stopped' && 'Recording complete — submitting…'}
      </p>
    </div>
  )
}
