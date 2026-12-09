import { useCallback, useRef, useState } from 'react'

type RecorderState = 'idle' | 'recording' | 'paused' | 'stopped'

const PREFERRED_AUDIO_MIMES = [
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/mp4',
  'audio/aac',
  'audio/ogg;codecs=opus',
  'audio/ogg',
]

function pickSupportedAudioMime(): string | undefined {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') {
    return undefined
  }
  return PREFERRED_AUDIO_MIMES.find((m) => MediaRecorder.isTypeSupported(m))
}

interface UseAudioRecorderReturn {
  state: RecorderState
  audioBlob: Blob | null
  audioUrl: string | null
  analyserData: Uint8Array | null
  start: () => Promise<void>
  pause: () => void
  resume: () => void
  stop: () => Promise<Blob | null>
  reset: () => void
  durationMs: number
}

export function useAudioRecorder(): UseAudioRecorderReturn {
  const [state, setState] = useState<RecorderState>('idle')
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null)
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const [analyserData, setAnalyserData] = useState<Uint8Array | null>(null)
  const [durationMs, setDurationMs] = useState(0)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const streamRef = useRef<MediaStream | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const animFrameRef = useRef<number>(0)
  const startTimeRef = useRef<number>(0)
  const durationTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const cleanupAudioContext = () => {
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close().catch(() => {})
      audioContextRef.current = null
    }
  }

  const startAnalyser = (stream: MediaStream) => {
    try {
      cleanupAudioContext()
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      if (!AudioCtx) return
      const ctx = new AudioCtx()
      if (ctx.state === 'suspended') {
        ctx.resume().catch(() => {})
      }
      audioContextRef.current = ctx
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 64
      source.connect(analyser)
      analyserRef.current = analyser

      const data = new Uint8Array(analyser.frequencyBinCount)
      const tick = () => {
        analyser.getByteFrequencyData(data)
        setAnalyserData(new Uint8Array(data))
        animFrameRef.current = requestAnimationFrame(tick)
      }
      tick()
    } catch {
      // Visual waveform is optional on strict mobile browsers
    }
  }

  const start = useCallback(async () => {
    chunksRef.current = []
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    streamRef.current = stream

    const chosenMime = pickSupportedAudioMime()
    const mr = chosenMime ? new MediaRecorder(stream, { mimeType: chosenMime }) : new MediaRecorder(stream)
    mediaRecorderRef.current = mr

    mr.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) chunksRef.current.push(e.data)
    }

    // Request 1s timeslices so mobile Safari/Chrome flush chunks reliably before stop
    mr.start(1000)
    setState('recording')
    setDurationMs(0)
    startTimeRef.current = Date.now()
    startAnalyser(stream)

    durationTimerRef.current = setInterval(() => {
      setDurationMs(Date.now() - startTimeRef.current)
    }, 500)
  }, [])

  const pause = useCallback(() => {
    mediaRecorderRef.current?.pause()
    setState('paused')
    cancelAnimationFrame(animFrameRef.current)
    if (durationTimerRef.current) clearInterval(durationTimerRef.current)
  }, [])

  const resume = useCallback(() => {
    mediaRecorderRef.current?.resume()
    setState('recording')
    startTimeRef.current = Date.now() - durationMs
    if (analyserRef.current) {
      const data = new Uint8Array(analyserRef.current.frequencyBinCount)
      const tick = () => {
        analyserRef.current?.getByteFrequencyData(data)
        setAnalyserData(new Uint8Array(data))
        animFrameRef.current = requestAnimationFrame(tick)
      }
      tick()
    }
    durationTimerRef.current = setInterval(() => setDurationMs(Date.now() - startTimeRef.current), 500)
  }, [durationMs])

  const stop = useCallback((): Promise<Blob | null> => {
    return new Promise((resolve) => {
      const mr = mediaRecorderRef.current
      if (!mr) { resolve(null); return }

      cancelAnimationFrame(animFrameRef.current)
      if (durationTimerRef.current) clearInterval(durationTimerRef.current)
      setAnalyserData(null)
      cleanupAudioContext()

      mr.onstop = () => {
        const actualType = mr.mimeType || chunksRef.current[0]?.type || 'audio/webm'
        const blob = new Blob(chunksRef.current, { type: actualType })
        const url = URL.createObjectURL(blob)
        setAudioBlob(blob)
        setAudioUrl(url)
        setState('stopped')
        streamRef.current?.getTracks().forEach(t => t.stop())
        resolve(blob)
      }
      mr.stop()
    })
  }, [])

  const reset = useCallback(() => {
    cleanupAudioContext()
    if (audioUrl) URL.revokeObjectURL(audioUrl)
    setAudioBlob(null)
    setAudioUrl(null)
    setState('idle')
    setDurationMs(0)
    chunksRef.current = []
  }, [audioUrl])

  return { state, audioBlob, audioUrl, analyserData, start, pause, resume, stop, reset, durationMs }
}
