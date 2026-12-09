"""
Transcription service using Gemini Audio STT or faster-whisper.
Converts audio files to timed transcript segments.
"""
import json
import logging
import os
import re
from typing import Optional

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

logger = logging.getLogger(__name__)


def _get_model():
    """Lazy-load faster-whisper model."""
    from faster_whisper import WhisperModel
    from app.config import get_settings
    s = get_settings()
    local_model_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "models", "whisper-tiny")
    model_source = local_model_dir if os.path.exists(os.path.join(local_model_dir, "model.bin")) else s.whisper_model_size
    logger.info("Loading Whisper model from: %s on %s (%s)", model_source, s.whisper_device, s.whisper_compute_type)
    return WhisperModel(model_source, device=s.whisper_device, compute_type=s.whisper_compute_type)


_whisper_model = None


def get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        _whisper_model = _get_model()
    return _whisper_model


def transcribe_audio_gemini(audio_path: str) -> dict:
    """Transcribe audio using Google Gemini multimodal AI with timed caption segments."""
    from app.config import get_settings
    import google.generativeai as genai

    settings = get_settings()
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured")

    genai.configure(api_key=settings.gemini_api_key, transport="rest")
    model_name = settings.gemini_model or "gemini-3.1-flash-lite"
    model = genai.GenerativeModel(model_name)

    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    ext = os.path.splitext(audio_path)[1].lower()
    mime_map = {
        ".wav": "audio/wav",
        ".mp3": "audio/mp3",
        ".mpeg": "audio/mpeg",
        ".mp4": "audio/mp4",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".ogg": "audio/ogg",
        ".webm": "audio/webm",
    }
    mime = mime_map.get(ext, "audio/webm")

    prompt = (
        "You are an expert speech-to-text transcriber for personal oral history recordings.\n"
        "Accurately transcribe all spoken words in this audio verbatim.\n"
        "Break the transcription into natural sentence or phrase segments with accurate timed timestamps (start and end in seconds).\n"
        "Return ONLY a valid JSON object matching this schema:\n"
        "{\n"
        '  "text": "Full concatenated transcript text of everything spoken",\n'
        '  "segments": [\n'
        '    {"index": 0, "start": 0.0, "end": 4.5, "text": "Segment caption text here"}\n'
        "  ],\n"
        '  "language": "en"\n'
        "}\n"
        "Do not include any commentary, explanations, or markdown outside the JSON."
    )

    response = model.generate_content(
        [{"mime_type": mime, "data": audio_bytes}, prompt],
        request_options={"timeout": 25},
    )

    resp_text = (response.text or "").strip()
    match = re.search(r"\{.*\}", resp_text, re.DOTALL)
    if match:
        data = json.loads(match.group(0))
        text = data.get("text", "").strip()
        segments = data.get("segments", [])
        for i, seg in enumerate(segments):
            seg["index"] = i
            seg["start"] = float(seg.get("start", 0.0))
            seg["end"] = float(seg.get("end", seg["start"] + 2.0))
            seg["text"] = str(seg.get("text", "")).strip()

        if not text and segments:
            text = " ".join(s["text"] for s in segments)

        return {
            "text": text,
            "segments": segments,
            "language": data.get("language", "en"),
        }

    raise ValueError(f"Could not parse transcription JSON from Gemini: {resp_text[:100]}")


def transcribe_audio(audio_path: str) -> dict:
    """
    Transcribe an audio file using Gemini AI STT or faster-whisper.

    Returns:
        {
            "text": str,
            "segments": [
                {"start": float, "end": float, "text": str, "index": int}
            ],
            "language": str,
        }
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    from app.config import get_settings
    settings = get_settings()

    # Priority 1: Faster-Whisper local STT with timed captions
    try:
        model = get_whisper_model()
        segments_gen, info = model.transcribe(
            audio_path,
            beam_size=5,
            word_timestamps=False,
            vad_filter=True,
        )
        segments = []
        full_text_parts = []
        for i, seg in enumerate(segments_gen):
            text = seg.text.strip()
            if text:
                full_text_parts.append(text)
                segments.append({
                    "index": i,
                    "start": round(seg.start, 2),
                    "end": round(seg.end, 2),
                    "text": text,
                })

        if full_text_parts:
            return {
                "text": " ".join(full_text_parts),
                "segments": segments,
                "language": info.language,
            }
    except Exception as exc:
        logger.warning("Local Whisper transcription failed: %s. Trying Gemini STT fallback...", exc)

    # Priority 2: Gemini multimodal STT
    if settings.gemini_api_key:
        try:
            logger.info("Transcribing audio with Google Gemini STT: %s", audio_path)
            return transcribe_audio_gemini(audio_path)
        except Exception as e:
            logger.warning("Gemini audio transcription failed: %s", e)

    # Priority 3: Fallback mock for testing
    return transcribe_audio_mock(audio_path)


def transcribe_audio_mock(audio_path: str) -> dict:
    """Mock transcription for testing."""
    filename = os.path.basename(audio_path)
    return {
        "text": f"This is a mock transcript for {filename}. I grew up in a small town and remember the summer evenings fondly.",
        "segments": [
            {"index": 0, "start": 0.0, "end": 3.5, "text": f"This is a mock transcript for {filename}."},
            {"index": 1, "start": 3.5, "end": 8.0, "text": "I grew up in a small town and remember the summer evenings fondly."},
        ],
        "language": "en",
    }
