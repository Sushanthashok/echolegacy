"""Moderation, recoverable trash, and notifications API."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession, joinedload, selectinload

from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.family import FamilyRole
from app.models.governance import ModerationLog, Notification, Report
from app.models.story import ModerationStatus, Story
from app.models.user import User, UserRole
from app.services import family_service, moderation_service, story_service
from app.api.stories import StoryOut

router = APIRouter(tags=["moderation"])


class ModerateRequest(BaseModel):
    action: str  # hide | trash | restore | request_review
    reason: Optional[str] = None


@router.post("/stories/{story_id}/moderate", response_model=StoryOut)
def moderate_story_route(
    story_id: str,
    payload: ModerateRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    try:
        updated = moderation_service.moderate_story(
            db, story, current_user, payload.action, payload.reason
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return StoryOut.from_model(updated, include_segments=True)


@router.get("/families/{family_id}/moderation")
def get_family_moderation_queue(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Return hidden/trashed/review_requested stories and moderation audit logs for a family."""
    membership = family_service.get_active_membership(db, current_user.id, family_id)
    if current_user.role != UserRole.admin:
        if not membership or membership.role not in (FamilyRole.admin, FamilyRole.moderator):
            raise HTTPException(status_code=403, detail="Family Administrator or Moderator required")

    flagged = (
        db.query(Story)
        .options(selectinload(Story.allowed_users))
        .filter(Story.family_id == family_id, Story.moderation_status != ModerationStatus.active)
        .order_by(Story.moderated_at.desc())
        .all()
    )
    logs = (
        db.query(ModerationLog)
        .options(joinedload(ModerationLog.actor))
        .filter(ModerationLog.family_id == family_id)
        .order_by(ModerationLog.timestamp.desc())
        .limit(100)
        .all()
    )
    reports = (
        db.query(Report)
        .options(joinedload(Report.reporter))
        .filter(Report.family_id == family_id, Report.status == "open")
        .order_by(Report.created_at.desc())
        .all()
    )

    return {
        "flagged_stories": [StoryOut.from_model(s) for s in flagged],
        "reports": [
            {
                "id": r.id,
                "story_id": r.story_id,
                "reporter_name": r.reporter.name if r.reporter else "Member",
                "reason": r.reason,
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in reports
        ],
        "logs": [
            {
                "id": l.id,
                "story_id": l.story_id,
                "story_title": l.story_title,
                "action": l.action,
                "actor_name": l.actor.name if l.actor else "System",
                "reason": l.reason,
                "timestamp": l.timestamp.isoformat() if l.timestamp else None,
            }
            for l in logs
        ],
    }


@router.get("/notifications")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    unread_count = sum(1 for n in items if not n.read_status)
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "family_id": n.family_id,
                "story_id": n.story_id,
                "message": n.message,
                "read_status": bool(n.read_status),
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.read_status = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.read_status == False,
    ).update({"read_status": True})
    db.commit()
    return {"ok": True}
