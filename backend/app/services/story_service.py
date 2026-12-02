"""
Story service — CRUD, FTS5 search, permissions, and ZIP export.
"""
import io
import json
import logging
import os
import zipfile
from datetime import datetime
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session as DBSession, selectinload

from app.config import get_settings
from app.models.family import FamilyRole
from app.models.story import ModerationStatus, Story, StoryAccess, StoryPermission, StorySegment, StoryStatus
from app.models.user import User, UserRole
from app.services import family_service, storage_service

logger = logging.getLogger(__name__)
settings = get_settings()


# ── Access control ─────────────────────────────────────────────────────────────

def can_read_story(
    story: Story,
    user: User,
    db: Optional[DBSession] = None,
    caller_membership=None,
) -> bool:
    if story.storyteller_id == user.id:
        return True
    if user.role == UserRole.admin:
        return True
    if not story.family_id:
        return False

    # Verify active membership in the story's family (reuse pre-fetched membership if provided)
    membership = caller_membership
    if membership is None:
        if db is not None:
            membership = family_service.get_active_membership(db, user.id, story.family_id)
            if not membership:
                return False
        elif user.family_id != story.family_id:
            return False

    # Hidden / trashed / review_requested stories are only visible to author or family admin/moderator
    mod_status = getattr(story, "moderation_status", ModerationStatus.active) or ModerationStatus.active
    if mod_status != ModerationStatus.active:
        if membership and membership.role in (FamilyRole.admin, FamilyRole.moderator):
            return True
        return False

    if story.permission == StoryPermission.all_family:
        return True
    if story.permission == StoryPermission.selected_family:
        allowed_ids = {a.user_id for a in story.allowed_users}
        return user.id in allowed_ids
    return False


def can_delete_story(story: Story, user: User, db: DBSession) -> bool:
    """Author, platform admin, or Family Admin/Moderator of the story's family can remove it."""
    if story.storyteller_id == user.id or user.role == UserRole.admin:
        return True
    if story.family_id:
        membership = family_service.get_active_membership(db, user.id, story.family_id)
        if membership and membership.role in (FamilyRole.admin, FamilyRole.moderator):
            return True
    return False


# ── CRUD ───────────────────────────────────────────────────────────────────────

def create_story(
    db: DBSession,
    storyteller_id: str,
    permission: str = "private",
    family_id: Optional[str] = None,
    life_stage: Optional[str] = None,
) -> Story:
    user = db.query(User).filter(User.id == storyteller_id).first()
    resolved_family_id = family_id
    if not resolved_family_id:
        fam_ids = family_service.get_user_family_ids(db, storyteller_id)
        if fam_ids:
            resolved_family_id = fam_ids[0]
        elif user:
            resolved_family_id = user.family_id

    story = Story(
        storyteller_id=storyteller_id,
        permission=permission,
        status=StoryStatus.draft,
        family_id=resolved_family_id,
        life_stage=life_stage,
    )
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


def get_story(db: DBSession, story_id: str) -> Optional[Story]:
    return db.query(Story).filter(Story.id == story_id).first()


def list_stories_for_user(
    db: DBSession,
    user: User,
    skip: int = 0,
    limit: int = 50,
    family_id: Optional[str] = None,
    portal_mode: bool = False,
) -> list[Story]:
    if family_id:
        if user.role != UserRole.admin:
            membership = family_service.get_active_membership(db, user.id, family_id)
            if not membership:
                raise PermissionError("You are not a member of this family")

        if portal_mode:
            access_ids = [a.story_id for a in db.query(StoryAccess).filter(StoryAccess.user_id == user.id).all()]
            query = (
                db.query(Story)
                .options(selectinload(Story.allowed_users))
                .filter(Story.family_id == family_id)
                .filter(Story.status.in_([StoryStatus.completed, StoryStatus.published]))
                .filter(Story.moderation_status == ModerationStatus.active)
                .filter(
                    (Story.permission == StoryPermission.all_family)
                    | (Story.storyteller_id == user.id)
                    | (Story.id.in_(access_ids))
                )
            )
            return query.order_by(Story.created_at.desc()).offset(skip).limit(limit).all()

        return (
            db.query(Story)
            .filter(Story.family_id == family_id, Story.storyteller_id == user.id)
            .order_by(Story.created_at.desc())
            .offset(skip).limit(limit).all()
        )

    if user.role == UserRole.admin and not portal_mode:
        return db.query(Story).order_by(Story.created_at.desc()).offset(skip).limit(limit).all()

    user_family_ids = family_service.get_user_family_ids(db, user.id)
    if user.role == UserRole.storyteller and not portal_mode:
        return (
            db.query(Story)
            .filter(Story.storyteller_id == user.id)
            .order_by(Story.created_at.desc())
            .offset(skip).limit(limit).all()
        )

    # Family portal without explicit header: strictly scope to user's active families
    if not user_family_ids:
        return []

    access_ids = [a.story_id for a in db.query(StoryAccess).filter(StoryAccess.user_id == user.id).all()]
    query = (
        db.query(Story)
        .options(selectinload(Story.allowed_users))
        .filter(Story.family_id.in_(user_family_ids))
        .filter(Story.status.in_([StoryStatus.completed, StoryStatus.published]))
        .filter(Story.moderation_status == ModerationStatus.active)
        .filter(
            (Story.permission == StoryPermission.all_family)
            | (Story.storyteller_id == user.id)
            | (Story.id.in_(access_ids))
        )
    )
    return query.order_by(Story.created_at.desc()).offset(skip).limit(limit).all()


def update_story(db: DBSession, story: Story, updates: dict) -> Story:
    allowed_user_ids = updates.pop("allowed_user_ids", None)
    for key, value in updates.items():
        if hasattr(story, key):
            setattr(story, key, value)

    if allowed_user_ids is not None:
        db.query(StoryAccess).filter(StoryAccess.story_id == story.id).delete()
        for uid in set(allowed_user_ids):
            # Only grant StoryAccess to active members of the story's family
            if not story.family_id or family_service.get_active_membership(db, uid, story.family_id):
                db.add(StoryAccess(story_id=story.id, user_id=uid))

    db.commit()
    db.refresh(story)
    return story


def delete_story(db: DBSession, story: Story) -> None:
    # Delete main audio file if exists
    if story.audio_path:
        storage_service.delete_file(story.audio_path)
    # Clean up associated session answer audio clips
    for sess in (story.sessions or []):
        for ans in (sess.answers or []):
            if ans.audio_path:
                storage_service.delete_file(ans.audio_path)
    # Cascade deletes segments, sessions, access via relationship
    db.delete(story)
    db.commit()


def update_story_segments(db: DBSession, story_id: str, segment_edits: list[dict]) -> list[StorySegment]:
    """Apply user edits to transcript segments and sync full_transcript on story."""
    for edit in segment_edits:
        seg = db.query(StorySegment).filter(
            StorySegment.story_id == story_id,
            StorySegment.segment_index == edit["index"]
        ).first()
        if seg:
            seg.edited_text = edit.get("text", seg.text)
        else:
            seg = StorySegment(
                story_id=story_id,
                segment_index=edit.get("index", 0),
                start_sec=edit.get("start_sec", 0.0),
                end_sec=edit.get("end_sec", 10.0),
                text=edit.get("text", ""),
                edited_text=edit.get("text", ""),
            )
            db.add(seg)
    db.commit()

    all_segments = db.query(StorySegment).filter(
        StorySegment.story_id == story_id
    ).order_by(StorySegment.segment_index).all()

    # Re-sync full_transcript and bump updated_at to fire FTS update trigger
    story = db.query(Story).filter(Story.id == story_id).first()
    if story:
        story.full_transcript = " ".join((s.edited_text or s.text) for s in all_segments)
        story.updated_at = datetime.utcnow()
        db.commit()

    return all_segments


def sanitize_fts5_query(raw_query: str) -> str:
    """Sanitize user search query for SQLite FTS5 MATCH to prevent syntax errors."""
    import re
    cleaned = re.sub(r'["\'\*\(\)\:\^\+\-\{\}\[\]]', ' ', raw_query).strip()
    tokens = [t for t in cleaned.split() if t]
    if not tokens:
        return ""
    # Search each token with prefix matching
    return " ".join(f'"{t}"*' for t in tokens)


# ── FTS5 Search ────────────────────────────────────────────────────────────────

def search_stories(
    db: DBSession,
    query: str,
    user: User,
    person_filter: Optional[str] = None,
    theme_filter: Optional[str] = None,
    decade_filter: Optional[str] = None,
    limit: int = 20,
    family_id: Optional[str] = None,
) -> list[Story]:
    """Full-text search using FTS5, then apply strict family + permission filter."""
    if not query and not person_filter and not theme_filter and not decade_filter:
        return list_stories_for_user(db, user, limit=limit, family_id=family_id, portal_mode=True)

    if family_id and user.role != UserRole.admin:
        if not family_service.get_active_membership(db, user.id, family_id):
            raise PermissionError("You are not a member of this family")

    sanitized_q = sanitize_fts5_query(query) if query else ""
    matched_ids = []

    if settings.database_url.startswith("sqlite") and sanitized_q:
        try:
            raw = db.execute(
                text("SELECT id FROM stories_fts WHERE stories_fts MATCH :q ORDER BY rank LIMIT :lim"),
                {"q": sanitized_q, "lim": limit * 3},
            ).fetchall()
            matched_ids = [row[0] for row in raw]
            stories = db.query(Story).filter(Story.id.in_(matched_ids)).all()
        except Exception as e:
            logger.warning("FTS5 match failed (%s); falling back to ILIKE", e)
            stories = db.query(Story).filter(
                (Story.title.ilike(f"%{query}%"))
                | (Story.summary.ilike(f"%{query}%"))
                | (Story.keywords.ilike(f"%{query}%"))
            ).limit(limit * 3).all()
    else:
        # Fallback for non-SQLite or empty sanitized query: ILIKE
        q_filter = db.query(Story)
        if query:
            q_filter = q_filter.filter(
                (Story.title.ilike(f"%{query}%"))
                | (Story.summary.ilike(f"%{query}%"))
                | (Story.keywords.ilike(f"%{query}%"))
            )
        if family_id:
            q_filter = q_filter.filter(Story.family_id == family_id)
        stories = q_filter.order_by(Story.created_at.desc()).limit(limit * 3).all()

    # Enforce strict family scope when active family is selected
    if family_id:
        stories = [s for s in stories if s.family_id == family_id]

    # Apply person / theme / decade filters
    if person_filter:
        stories = [s for s in stories if s.people and person_filter.lower() in s.people.lower()]
    if theme_filter:
        stories = [s for s in stories if s.themes and theme_filter.lower() in s.themes.lower()]
    if decade_filter:
        stories = [s for s in stories if s.timeline_year and decade_filter in s.timeline_year]

    # Strict family + permission + active moderation gate
    accessible = [s for s in stories if can_read_story(s, user, db) and (getattr(s, "moderation_status", ModerationStatus.active) == ModerationStatus.active)]
    if family_id or user.role == UserRole.family_member:
        accessible = [s for s in accessible if s.status in (StoryStatus.completed, StoryStatus.published)]
    return accessible[:limit]


# ── Enrichment application ─────────────────────────────────────────────────────

def apply_enrichment(db: DBSession, story: Story, enrichment) -> Story:
    """Write LLM enrichment result to the story record."""
    story.title = enrichment.title
    story.summary = enrichment.summary
    story.keywords = json.dumps([k for k in enrichment.keywords])
    story.themes = json.dumps([t for t in enrichment.themes])
    story.people = json.dumps([{"name": p.name, "relationship": p.relationship} for p in enrichment.people])
    story.places = json.dumps(enrichment.places)
    story.timeline_year = enrichment.timeline.year_or_decade
    story.timeline_confidence = enrichment.timeline.confidence
    db.commit()
    db.refresh(story)
    return story


# ── ZIP Export ─────────────────────────────────────────────────────────────────

def export_story_zip(story: Story) -> bytes:
    """
    Build an in-memory ZIP with:
    - transcript.txt
    - metadata.json
    - audio file (if present)
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # Transcript
        transcript = story.full_transcript or ""
        zf.writestr("transcript.txt", transcript)

        # Metadata
        metadata = {
            "id": story.id,
            "title": story.title,
            "summary": story.summary,
            "keywords": json.loads(story.keywords) if story.keywords else [],
            "themes": json.loads(story.themes) if story.themes else [],
            "people": json.loads(story.people) if story.people else [],
            "places": json.loads(story.places) if story.places else [],
            "timeline_year": story.timeline_year,
            "timeline_confidence": story.timeline_confidence,
            "permission": story.permission,
            "created_at": story.created_at.isoformat() if story.created_at else None,
        }
        zf.writestr("metadata.json", json.dumps(metadata, indent=2))

        # Audio
        if story.audio_path and storage_service.exists(story.audio_path):
            audio_name = os.path.basename(story.audio_path)
            audio_bytes = storage_service.load_bytes(story.audio_path)
            if audio_bytes is not None:
                zf.writestr(audio_name, audio_bytes)

    buf.seek(0)
    return buf.read()
