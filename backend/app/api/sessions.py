"""
Sessions API — start interview sessions, record consent, submit answers,
skip/complete, and retrieve session state.
"""
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession
from starlette.concurrency import run_in_threadpool

from app.ai import get_llm_provider
from app.ai.interview_engine import InterviewEngine
from app.config import get_settings
from app.database import get_db
from app.middleware.auth_middleware import get_current_user, require_storyteller
from app.middleware.rate_limit import ai_limiter, get_client_ip
from app.models.session import InterviewSession, SessionAnswer, SessionStatus
from app.models.story import Story
from app.models.user import User, UserRole
from app.services import audit_service, family_service, session_service, story_service, upload_guard

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sessions", tags=["sessions"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateSessionRequest(BaseModel):
    life_stage: Optional[str] = None  # childhood | family | work | migration | traditions | lessons
    permission: str = "private"
    family_id: Optional[str] = None


class SessionResponse(BaseModel):
    id: str
    story_id: str
    status: str
    current_question: Optional[str]
    life_stage: Optional[str]
    consent_recorded: bool
    answer_count: int

    model_config = {"from_attributes": True}


class AnswerResponse(BaseModel):
    answer_id: str
    transcript: str
    next_question: Optional[str]
    session_status: str


class ConsentResponse(BaseModel):
    session_id: str
    status: str
    first_question: str


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_session_or_404(db: DBSession, session_id: str, user: User) -> InterviewSession:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    return session


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: CreateSessionRequest,
    request: Request,
    x_family_id: Optional[str] = Header(default=None, alias="X-Family-Id"),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Start a new interview session. Creates a draft story bound to the active family."""
    target_family_id = payload.family_id or x_family_id
    user_family_ids = family_service.get_user_family_ids(db, current_user.id)

    if target_family_id:
        if current_user.role != UserRole.admin and not family_service.get_active_membership(db, current_user.id, target_family_id):
            raise HTTPException(status_code=403, detail="You are not an active member of this family")
    elif user_family_ids:
        target_family_id = user_family_ids[0]
    elif current_user.role not in (UserRole.storyteller, UserRole.admin):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    story = story_service.create_story(
        db, current_user.id, payload.permission, family_id=target_family_id, life_stage=payload.life_stage
    )

    # Get a starter question
    engine = InterviewEngine(get_llm_provider())
    first_question = engine.get_starter_question(payload.life_stage)

    session = session_service.create_session(
        db, story.id, current_user.id, payload.life_stage, first_question
    )
    audit_service.log_event(
        db, action="create_session", user_id=current_user.id,
        resource_type="session", resource_id=session.id,
        ip_address=get_client_ip(request),
    )
    return SessionResponse(
        id=session.id,
        story_id=story.id,
        status=session.status,
        current_question=session.current_question,
        life_stage=session.life_stage,
        consent_recorded=session.consent_recorded,
        answer_count=0,
    )


@router.post("/{session_id}/consent", response_model=ConsentResponse)
def record_consent(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Record that the storyteller has given verbal consent to be recorded."""
    session = _get_session_or_404(db, session_id, current_user)
    if session.status != SessionStatus.pending_consent:
        raise HTTPException(status_code=400, detail="Consent already recorded")
    session = session_service.record_consent(db, session_id)
    return ConsentResponse(
        session_id=session.id,
        status=session.status,
        first_question=session.current_question or "",
    )


@router.post("/{session_id}/answer", response_model=AnswerResponse)
async def submit_answer(
    session_id: str,
    request: Request,
    audio: UploadFile = File(...),
    question: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """
    Accept an audio chunk for one answer.
    Transcribes it, then generates the next follow-up question via the LLM.
    """
    ai_limiter.check(f"answer:{current_user.id}:{get_client_ip(request)}")
    session = _get_session_or_404(db, session_id, current_user)

    if session.status == SessionStatus.pending_consent:
        raise HTTPException(status_code=400, detail="Consent must be recorded before answering")
    if session.status == SessionStatus.completed:
        raise HTTPException(status_code=400, detail="Session is already completed")

    # Bounded chunked read with 25MB safety ceiling & audio verification
    MAX_SIZE = 25 * 1024 * 1024
    audio_bytes = await upload_guard.read_upload_limited(
        audio, MAX_SIZE, empty_msg="Uploaded audio recording is empty"
    )
    upload_guard.validate_audio_payload(audio_bytes, audio.content_type or "")

    # Determine whether to use mock transcription (for testing)
    use_mock = not _speech_to_text_available()

    # Offload CPU-bound inference and file I/O to worker threadpool
    answer, transcript = await run_in_threadpool(
        session_service.process_answer,
        db,
        session,
        question,
        audio_bytes,
        use_mock,
        audio.content_type,
        audio.filename,
    )

    # Cap session at 10 follow-up questions
    MAX_FOLLOWUPS = 10
    answer_count = len(session.answers)

    if answer_count > MAX_FOLLOWUPS:
        # Reached question limit — complete session automatically
        next_q = None
        session.current_question = None
    else:
        # Generate next question with safe fallback so audio is never lost to LLM failures
        history = session_service.build_session_history(session)
        engine = InterviewEngine(get_llm_provider())
        try:
            next_q = await engine.next_question(history, transcript, session.life_stage)
        except Exception:
            next_q = engine.get_starter_question(session.life_stage)
        session.current_question = next_q

    db.commit()

    return AnswerResponse(
        answer_id=answer.id,
        transcript=transcript,
        next_question=next_q,
        session_status=session.status,
    )


@router.post("/{session_id}/skip")
def skip_question(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Skip the current question without recording audio."""
    session = _get_session_or_404(db, session_id, current_user)
    current_q = session.current_question or ""
    session_service.skip_question(db, session, current_q)

    engine = InterviewEngine(get_llm_provider())
    next_q = engine.get_starter_question(session.life_stage)
    session.current_question = next_q
    db.commit()
    return {"skipped": True, "next_question": next_q}


@router.post("/{session_id}/complete")
def complete_session(
    session_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Mark the session as completed."""
    session = _get_session_or_404(db, session_id, current_user)
    session = session_service.complete_session(db, session)
    audit_service.log_event(
        db, action="complete_session", user_id=current_user.id,
        resource_type="session", resource_id=session.id,
        ip_address=get_client_ip(request),
    )
    return {"status": "completed", "story_id": session.story_id}


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    session = _get_session_or_404(db, session_id, current_user)
    return SessionResponse(
        id=session.id,
        story_id=session.story_id,
        status=session.status,
        current_question=session.current_question,
        life_stage=session.life_stage,
        consent_recorded=session.consent_recorded,
        answer_count=len(session.answers),
    )


def _speech_to_text_available() -> bool:
    settings = get_settings()
    if settings.gemini_api_key:
        return True
    try:
        import faster_whisper  # noqa
        return True
    except ImportError:
        return False
