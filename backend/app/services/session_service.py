"""
Session service — manages interview session lifecycle, audio saving, and transcription.
"""
import json
import logging
import os
import shutil
import subprocess
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session as DBSession

from app.config import get_settings
from app.models.session import InterviewSession, SessionAnswer, SessionStatus
from app.models.story import Story, StorySegment, StoryStatus
from app.services import storage_service
from app.services.transcription_service import transcribe_audio, transcribe_audio_mock

logger = logging.getLogger(__name__)
settings = get_settings()


def _audio_dir() -> str:
    path = settings.audio_storage_path
    os.makedirs(path, exist_ok=True)
    return path


def create_session(
    db: DBSession,
    story_id: str,
    user_id: str,
    life_stage: Optional[str] = None,
    first_question: str = "",
) -> InterviewSession:
    session = InterviewSession(
        story_id=story_id,
        user_id=user_id,
        status=SessionStatus.pending_consent,
        life_stage=life_stage,
        current_question=first_question,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def record_consent(db: DBSession, session_id: str) -> InterviewSession:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise ValueError(f"Session {session_id} not found")
    session.consent_recorded = True
    session.consent_recorded_at = datetime.utcnow()
    session.status = SessionStatus.active
    db.commit()
    db.refresh(session)
    return session


def _resolve_audio_format(content_type: Optional[str], filename: Optional[str]) -> tuple[str, str]:
    """Return canonical (extension, mime_type) for desktop Chrome/Firefox (webm/ogg) & mobile Safari (mp4/aac)."""
    raw_mime = (content_type or "").split(";")[0].strip().lower()
    ext = os.path.splitext(filename or "")[1].lower()
    if raw_mime in ("audio/mp4", "video/mp4", "audio/aac", "audio/x-m4a") or ext in (".mp4", ".m4a", ".aac"):
        return (".m4a" if ext == ".m4a" else ".mp4"), "audio/mp4"
    if raw_mime == "audio/ogg" or ext == ".ogg":
        return ".ogg", "audio/ogg"
    if raw_mime in ("audio/wav", "audio/x-wav") or ext == ".wav":
        return ".wav", "audio/wav"
    if raw_mime in ("audio/mpeg", "audio/mp3") or ext == ".mp3":
        return ".mp3", "audio/mpeg"
    return ".webm", "audio/webm"


def save_audio_chunk(
    audio_bytes: bytes,
    session_id: str,
    answer_index: int,
    first_answer_ref: Optional[str] = None,
    ext: str = ".webm",
) -> str:
    """Save raw audio bytes and return local file path, auto-repairing missing WebM headers cleanly even on stateless S3 nodes."""
    filename = f"session_{session_id}_answer_{answer_index}{ext}"
    path = os.path.join(_audio_dir(), filename)

    # Only run WebM EBML header repair for WebM chunks
    if ext == ".webm" and len(audio_bytes) > 4 and audio_bytes[:4] != b"\x1a\x45\xdf\xa3":
        h0 = b""
        first_answer_p = os.path.join(_audio_dir(), f"session_{session_id}_answer_0.webm")
        if os.path.exists(first_answer_p):
            with open(first_answer_p, "rb") as f0:
                h0 = f0.read(2048)
        elif first_answer_ref and first_answer_ref.endswith(".webm") and storage_service.exists(first_answer_ref):
            raw0 = storage_service.load_bytes(first_answer_ref)
            if raw0:
                h0 = raw0[:2048]
        if h0:
            cpos = h0.find(b"\x1f\x43\xb6\x75")
            if cpos != -1:
                header = h0[:cpos]
                cpos_new = audio_bytes.find(b"\x1f\x43\xb6\x75")
                if cpos_new != -1:
                    audio_bytes = header + audio_bytes[cpos_new:]

    with open(path, "wb") as f:
        f.write(audio_bytes)
    return path


def process_answer(
    db: DBSession,
    session: InterviewSession,
    question: str,
    audio_bytes: bytes,
    use_mock_transcription: bool = False,
    content_type: Optional[str] = None,
    filename: Optional[str] = None,
) -> tuple[SessionAnswer, str]:
    """
    Save audio, transcribe it, store the answer, return (answer, transcript).
    """
    ext, canonical_mime = _resolve_audio_format(content_type, filename)
    answer_index = len(session.answers)
    first_answer_ref = next(
        (a.audio_path for a in session.answers if a.answer_index == 0 and a.audio_path),
        None,
    )
    local_audio_path = save_audio_chunk(
        audio_bytes, session.id, answer_index, first_answer_ref=first_answer_ref, ext=ext
    )

    # Transcribe
    try:
        if use_mock_transcription:
            result = transcribe_audio_mock(local_audio_path)
        else:
            result = transcribe_audio(local_audio_path)
        transcript = result["text"]
        segments_data = result["segments"]
    except Exception as exc:
        logger.warning("Transcription failed, falling back to empty: %s", exc)
        transcript = ""
        segments_data = []

    stored_audio_ref = local_audio_path
    if settings.storage_backend == "s3":
        with open(local_audio_path, "rb") as af:
            repaired_bytes = af.read()
        stored_audio_ref = storage_service.save_bytes(
            key=f"audio/{os.path.basename(local_audio_path)}",
            data=repaired_bytes,
            content_type=canonical_mime,
            local_dir=_audio_dir(),
        )

    # Store answer
    answer = SessionAnswer(
        session_id=session.id,
        answer_index=answer_index,
        question=question,
        audio_path=stored_audio_ref,
        transcript=transcript,
    )
    db.add(answer)

    # Append segments to story (offset timestamps for stitched multi-clip playback)
    story = session.story
    existing_count = len(story.segments)
    time_offset = max((s.end_sec for s in story.segments if s.end_sec is not None), default=0.0)
    for seg in segments_data:
        db.add(StorySegment(
            story_id=story.id,
            segment_index=existing_count + seg["index"],
            start_sec=round(time_offset + seg["start"], 2),
            end_sec=round(time_offset + seg["end"], 2),
            text=seg["text"],
        ))

    # Update full transcript on story
    all_transcripts = [a.transcript or "" for a in session.answers] + [transcript]
    story.full_transcript = "\n\n".join(t for t in all_transcripts if t)
    story.status = StoryStatus.in_progress

    db.commit()
    db.refresh(answer)
    return answer, transcript


def build_session_history(session: InterviewSession) -> list[dict]:
    """Return OpenAI-style message history for the LLM."""
    history = []
    for answer in sorted(session.answers, key=lambda a: a.answer_index):
        history.append({"role": "assistant", "content": answer.question})
        if answer.transcript:
            history.append({"role": "user", "content": answer.transcript})
    return history


def stitch_session_audio(session: InterviewSession) -> Optional[str]:
    """
    Concatenate answer audio clips into a single master audio file for the story.
    Uses ffmpeg concat demuxer if multiple clips exist and ffmpeg is installed.
    Supports both local disk and S3/R2-backed audio chunks.
    """
    answers = sorted(
        [a for a in session.answers if a.audio_path and storage_service.exists(a.audio_path)],
        key=lambda a: a.answer_index,
    )
    if not answers:
        return None

    if len(answers) == 1:
        return answers[0].audio_path

    # Materialize S3 chunks locally when needed for ffmpeg concatenation
    local_clip_paths: list[str] = []
    temp_downloads: list[str] = []
    for ans in answers:
        if storage_service.is_s3_ref(ans.audio_path):
            local_tmp = os.path.join(_audio_dir(), os.path.basename(ans.audio_path))
            if not os.path.exists(local_tmp):
                data = storage_service.load_bytes(ans.audio_path)
                if data is not None:
                    with open(local_tmp, "wb") as tf:
                        tf.write(data)
                    temp_downloads.append(local_tmp)
            if os.path.exists(local_tmp):
                local_clip_paths.append(local_tmp)
        elif os.path.exists(ans.audio_path):
            local_clip_paths.append(ans.audio_path)

    if len(local_clip_paths) <= 1:
        return answers[0].audio_path

    out_filename = f"story_{session.story_id}_master.webm"
    out_path = os.path.join(_audio_dir(), out_filename)

    # Check ffmpeg availability
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        logger.warning("ffmpeg not found on PATH; defaulting master audio to first clip")
        return answers[0].audio_path

    # Build concat file list (use fast stream copy if all clips are WebM, otherwise transcode mixed mobile/desktop formats)
    all_webm = all(p.lower().endswith(".webm") for p in local_clip_paths)
    concat_list_path = os.path.join(_audio_dir(), f"concat_{session.id}.txt")
    try:
        if all_webm:
            with open(concat_list_path, "w", encoding="utf-8") as f:
                for clip_p in local_clip_paths:
                    abs_p = os.path.abspath(clip_p).replace("\\", "/")
                    f.write(f"file '{abs_p}'\n")

            cmd = [
                ffmpeg_bin, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_list_path,
                "-c", "copy",
                out_path,
            ]
        else:
            cmd = [ffmpeg_bin, "-y"]
            for clip_p in local_clip_paths:
                cmd.extend(["-i", clip_p])
            filter_in = "".join(f"[{i}:a]" for i in range(len(local_clip_paths)))
            cmd.extend([
                "-filter_complex", f"{filter_in}concat=n={len(local_clip_paths)}:v=0:a=1[outa]",
                "-map", "[outa]",
                "-c:a", "libopus",
                "-b:a", "48k",
                out_path,
            ])
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        if result.returncode == 0 and os.path.exists(out_path):
            logger.info("Successfully stitched %d audio clips into %s", len(answers), out_path)
            if settings.storage_backend == "s3":
                with open(out_path, "rb") as mf:
                    master_bytes = mf.read()
                s3_master = storage_service.save_bytes(
                    key=f"audio/{out_filename}",
                    data=master_bytes,
                    content_type="audio/webm",
                    local_dir=_audio_dir(),
                )
                return s3_master
            return out_path
        else:
            logger.warning("ffmpeg concat failed (code %d): %s; fallback to first clip", result.returncode, result.stderr[:200])
            return answers[0].audio_path
    except Exception as e:
        logger.error("Audio stitching failed: %s", e)
        return answers[0].audio_path
    finally:
        cleanup_paths = [concat_list_path, *temp_downloads]
        if settings.storage_backend == "s3":
            cleanup_paths.append(out_path)
        for p in cleanup_paths:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


def complete_session(db: DBSession, session: InterviewSession) -> InterviewSession:
    session.status = SessionStatus.completed
    session.completed_at = datetime.utcnow()
    story = session.story
    story.status = StoryStatus.completed

    master_audio = stitch_session_audio(session)
    if master_audio:
        story.audio_path = master_audio

    # Calculate total duration from story segments
    if story.segments:
        story.duration_seconds = max((s.end_sec for s in story.segments if s.end_sec), default=0.0)

    db.commit()
    db.refresh(session)
    return session


def skip_question(
    db: DBSession,
    session: InterviewSession,
    question: str,
) -> SessionAnswer:
    """Record a skipped question with no audio/transcript."""
    answer_index = len(session.answers)
    answer = SessionAnswer(
        session_id=session.id,
        answer_index=answer_index,
        question=question,
        skipped=True,
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer
