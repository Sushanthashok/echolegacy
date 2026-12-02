import React, { useEffect, useRef, useState } from 'react'
import { Play, Pause, Volume2 } from 'lucide-react'
import type { Segment } from '../api/stories'

interface AudioPlayerProps {
  src: string
  segments?: Segment[]
  onTimeUpdate?: (currentSec: number) => void
}

export const AudioPlayer: React.FC<AudioPlayerProps> = ({ src, segments = [], onTimeUpdate }) => {
  const audioRef = useRef<HTMLAudioElement>(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [volume, setVolume] = useState(1)

  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return
    const onTimeUpdate = () => setCurrentTime(audio.currentTime)
    const onDurationChange = () => setDuration(audio.duration)
    const onEnded = () => setIsPlaying(false)
    audio.addEventListener('timeupdate', onTimeUpdate)
    audio.addEventListener('durationchange', onDurationChange)
    audio.addEventListener('ended', onEnded)
    return () => {
      audio.removeEventListener('timeupdate', onTimeUpdate)
      audio.removeEventListener('durationchange', onDurationChange)
      audio.removeEventListener('ended', onEnded)
    }
  }, [src])

  useEffect(() => {
    onTimeUpdate?.(currentTime)
  }, [currentTime, onTimeUpdate])

  const toggle = async () => {
    const audio = audioRef.current
    if (!audio) return
    if (isPlaying) {
      audio.pause()
      setIsPlaying(false)
    } else {
      await audio.play()
      setIsPlaying(true)
    }
  }

  const seek = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!audioRef.current || !duration) return
    const rect = e.currentTarget.getBoundingClientRect()
    const frac = (e.clientX - rect.left) / rect.width
    audioRef.current.currentTime = frac * duration
  }

  const seekToSegment = (seg: Segment) => {
    if (audioRef.current) {
      audioRef.current.currentTime = seg.start_sec
      audioRef.current.play()
      setIsPlaying(true)
    }
  }

  const formatTime = (s: number) =>
    `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

  const progress = duration ? (currentTime / duration) * 100 : 0
  const activeSegIdx = segments.findIndex(
    s => currentTime >= s.start_sec && currentTime < s.end_sec
  )

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <audio ref={audioRef} src={src} preload="metadata" />

      {/* Progress bar */}
      <div
        className="progress-track"
        onClick={seek}
        role="slider"
        aria-label="Audio position"
        aria-valuemin={0}
        aria-valuemax={duration}
        aria-valuenow={currentTime}
        tabIndex={0}
        onKeyDown={(e) => {
          if (!audioRef.current) return
          if (e.key === 'ArrowRight') audioRef.current.currentTime += 5
          if (e.key === 'ArrowLeft') audioRef.current.currentTime -= 5
        }}
      >
        <div className="progress-fill" style={{ width: `${progress}%` }} />
      </div>

      {/* Controls row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <button
          className="btn btn-primary btn-sm"
          onClick={toggle}
          aria-label={isPlaying ? 'Pause' : 'Play'}
        >
          {isPlaying ? <Pause size={16} /> : <Play size={16} />}
          {isPlaying ? 'Pause' : 'Play'}
        </button>

        <span style={{ fontSize: 13, color: 'var(--color-text-muted)', fontVariantNumeric: 'tabular-nums' }}>
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginLeft: 'auto' }}>
          <Volume2 size={14} style={{ color: 'var(--color-text-muted)' }} />
          <input
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={volume}
            onChange={(e) => {
              const v = Number(e.target.value)
              setVolume(v)
              if (audioRef.current) audioRef.current.volume = v
            }}
            aria-label="Volume"
            style={{ width: 70, accentColor: 'var(--color-amber-500)' }}
          />
        </div>
      </div>

      {/* Synced transcript segments */}
      {segments.length > 0 && (
        <div
          className="transcript-scroll"
          style={{ display: 'flex', flexDirection: 'column', gap: 4, marginTop: 8 }}
        >
          {segments.map((seg, idx) => (
            <div
              key={seg.id}
              className={idx === activeSegIdx ? 'segment-active' : ''}
              style={{
                padding: '6px 12px',
                borderRadius: 6,
                cursor: 'pointer',
                fontSize: 14,
                lineHeight: 1.6,
                color: idx === activeSegIdx ? 'var(--color-text-primary)' : 'var(--color-text-secondary)',
                transition: 'all 200ms ease',
              }}
              onClick={() => seekToSegment(seg)}
              title={`Jump to ${seg.start_sec.toFixed(1)}s`}
            >
              <span style={{ fontSize: 11, color: 'var(--color-text-muted)', marginRight: 8, fontVariantNumeric: 'tabular-nums' }}>
                {Math.floor(seg.start_sec / 60)}:{String(Math.floor(seg.start_sec % 60)).padStart(2, '0')}
              </span>
              {seg.text}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
