"""
Stories API — CRUD, enrichment, transcript editing, search, and export.
"""
import json
import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession

from app.config import get_settings
from app.database import get_db
from app.middleware.auth_middleware import get_current_user, resolve_media_user
from app.middleware.rate_limit import ai_limiter, get_client_ip
from app.models.story import Story, StorySegment
from app.models.user import User
from app.services import audit_service, enrichment_service, storage_service, story_service

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/stories", tags=["stories"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class SegmentOut(BaseModel):
    id: str
    index: int
    start_sec: float
    end_sec: float
    text: str

    @classmethod
    def from_model(cls, seg: StorySegment):
        return cls(
            id=seg.id,
            index=seg.segment_index,
            start_sec=seg.start_sec,
            end_sec=seg.end_sec,
            text=seg.edited_text if seg.edited_text else seg.text,
        )


class StoryOut(BaseModel):
    id: str
    title: Optional[str]
    summary: Optional[str]
    keywords: list
    themes: list
    people: list
    places: list
    timeline_year: Optional[str]
    timeline_confidence: Optional[str]
    life_stage: Optional[str] = None
    permission: str
    status: str
    enrichment_reviewed: bool
    storyteller_id: str
    family_id: Optional[str] = None
    moderation_status: str = "active"
    moderation_reason: Optional[str] = None
    deleted_at: Optional[str] = None
    allowed_user_ids: list[str] = []
    duration_seconds: Optional[float]
    created_at: Optional[str]
    audio_path: Optional[str] = None
    segments: list[SegmentOut] = []

    @classmethod
    def from_model(cls, s: Story, include_segments: bool = False):
        return cls(
            id=s.id,
            title=s.title,
            summary=s.summary,
            keywords=json.loads(s.keywords) if s.keywords else [],
            themes=json.loads(s.themes) if s.themes else [],
            people=json.loads(s.people) if s.people else [],
            places=json.loads(s.places) if s.places else [],
            timeline_year=s.timeline_year,
            timeline_confidence=s.timeline_confidence,
            life_stage=s.life_stage,
            permission=s.permission,
            status=s.status,
            enrichment_reviewed=s.enrichment_reviewed or False,
            storyteller_id=s.storyteller_id,
            family_id=s.family_id,
            moderation_status=(s.moderation_status.value if hasattr(s.moderation_status, "value") else s.moderation_status) or "active",
            moderation_reason=s.moderation_reason,
            deleted_at=s.deleted_at.isoformat() if s.deleted_at else None,
            allowed_user_ids=[a.user_id for a in s.allowed_users] if s.allowed_users else [],
            duration_seconds=s.duration_seconds,
            created_at=s.created_at.isoformat() if s.created_at else None,
            audio_path=s.audio_path,
            segments=[SegmentOut.from_model(seg) for seg in sorted(s.segments, key=lambda x: x.segment_index)] if include_segments else [],
        )


class UpdateStoryRequest(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[list[str]] = None
    themes: Optional[list[str]] = None
    people: Optional[list[dict]] = None
    places: Optional[list[str]] = None
    timeline_year: Optional[str] = None
    life_stage: Optional[str] = None
    permission: Optional[str] = None
    enrichment_reviewed: Optional[bool] = None
    allowed_user_ids: Optional[list[str]] = None


class SegmentEditRequest(BaseModel):
    index: int
    text: str


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=list[StoryOut])
def list_stories(
    skip: int = 0,
    limit: int = 50,
    portal: bool = Query(False),
    x_family_id: Optional[str] = Header(default=None, alias="X-Family-Id"),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    try:
        stories = story_service.list_stories_for_user(
            db, current_user, skip=skip, limit=limit, family_id=x_family_id, portal_mode=portal
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    return [StoryOut.from_model(s) for s in stories]


@router.get("/search", response_model=list[StoryOut])
def search(
    q: str = Query(""),
    person: Optional[str] = Query(None),
    theme: Optional[str] = Query(None),
    decade: Optional[str] = Query(None),
    limit: int = 50,
    x_family_id: Optional[str] = Header(default=None, alias="X-Family-Id"),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    try:
        results = story_service.search_stories(
            db, q, current_user,
            person_filter=person,
            theme_filter=theme,
            decade_filter=decade,
            limit=limit,
            family_id=x_family_id,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    return [StoryOut.from_model(s) for s in results]


@router.get("/{story_id}", response_model=StoryOut)
def get_story(
    story_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    return StoryOut.from_model(story, include_segments=True)


@router.patch("/{story_id}", response_model=StoryOut)
def update_story(
    story_id: str,
    payload: UpdateStoryRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.storyteller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")

    updates = payload.model_dump(exclude_none=True)
    # Serialize list fields back to JSON strings
    for field in ("keywords", "themes", "people", "places"):
        if field in updates:
            updates[field] = json.dumps(updates[field])

    story = story_service.update_story(db, story, updates)
    return StoryOut.from_model(story, include_segments=True)


@router.delete("/{story_id}", status_code=204)
def delete_story(
    story_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_delete_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    audit_service.log_event(
        db, action="delete_story", user_id=current_user.id,
        resource_type="story", resource_id=story_id,
        ip_address=get_client_ip(request),
    )
    story_service.delete_story(db, story)


@router.patch("/{story_id}/segments", response_model=list[SegmentOut])
def edit_segments(
    story_id: str,
    edits: list[SegmentEditRequest],
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Allow storytellers to correct transcript segments."""
    story = story_service.get_story(db, story_id)
    if not story or (story.storyteller_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    segments = story_service.update_story_segments(db, story_id, [e.model_dump() for e in edits])
    return [SegmentOut.from_model(s) for s in segments]


@router.post("/{story_id}/enrich", response_model=StoryOut)
async def enrich(
    story_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Trigger LLM enrichment on a story's transcript."""
    ai_limiter.check(f"enrich:{current_user.id}:{get_client_ip(request)}")
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.storyteller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    story = await enrichment_service.run_enrichment(db, story)
    return StoryOut.from_model(story, include_segments=True)


@router.get("/{story_id}/audio")
def get_story_audio(
    story_id: str,
    user: User = Depends(resolve_media_user),
    db: DBSession = Depends(get_db),
):
    """
    Authenticated audio streaming endpoint supporting HTTP 206 Partial Content.
    Accepts Authorization header or short-lived scoped ?token= (type='media').
    """

    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, user, db):
        raise HTTPException(status_code=403, detail="Access denied")

    audio_file = story.audio_path
    if not audio_file or not storage_service.exists(audio_file):
        # Fallback to the first answer's audio if story master audio is not yet stitched
        audio_file = None
        if story.sessions:
            for sess in story.sessions:
                for ans in sess.answers:
                    if ans.audio_path and storage_service.exists(ans.audio_path):
                        audio_file = ans.audio_path
                        break
                if audio_file:
                    break

    if not audio_file or not storage_service.exists(audio_file):
        raise HTTPException(status_code=404, detail="Audio recording not found")

    ext = os.path.splitext(audio_file)[1].lower()
    media_type = (
        "audio/webm" if ext == ".webm"
        else "audio/mp4" if ext in (".mp4", ".m4a", ".aac")
        else "audio/ogg" if ext == ".ogg"
        else "audio/wav" if ext == ".wav"
        else "audio/mpeg"
    )

    if storage_service.is_s3_ref(audio_file):
        if settings.s3_use_presigned_urls:
            return RedirectResponse(url=storage_service.generate_presigned_url(audio_file))
        return StreamingResponse(
            storage_service.iter_chunks(audio_file),
            media_type=media_type,
            headers={"Content-Disposition": f'inline; filename="{os.path.basename(audio_file)}"'},
        )

    return FileResponse(
        path=audio_file,
        media_type=media_type,
        filename=os.path.basename(audio_file),
    )


@router.get("/{story_id}/export")
def export_story(
    story_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Download a ZIP with transcript, metadata JSON, and audio."""
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    zip_bytes = story_service.export_story_zip(story)
    filename = f"story_{story_id[:8]}.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
