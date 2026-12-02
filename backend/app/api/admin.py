"""Admin API — audit log, user management."""
import os
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.config import get_settings
from app.database import get_db
from app.middleware.auth_middleware import require_admin
from app.models.user import User
from app.services.audit_service import get_audit_log

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit-log")
def audit_log(
    limit: int = 100,
    offset: int = 0,
    _: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    logs = get_audit_log(db, limit=limit, offset=offset)
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "ip_address": l.ip_address,
            "timestamp": l.timestamp.isoformat() if l.timestamp else None,
        }
        for l in logs
    ]


@router.get("/users")
def list_users(
    limit: int = 100,
    offset: int = 0,
    _: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    from app.models.user import User as UserModel
    users = db.query(UserModel).order_by(UserModel.created_at.desc()).offset(offset).limit(min(limit, 500)).all()
    return [
        {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "is_active": u.is_active}
        for u in users
    ]


@router.delete("/delete-all-data")
def delete_all_data(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    if get_settings().app_env.lower() == "production" and os.environ.get("ALLOW_ADMIN_PURGE_ALL", "").lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bulk purge of all stories is disabled in production unless ALLOW_ADMIN_PURGE_ALL=true",
        )
    from app.models.story import Story
    from app.services.story_service import delete_story
    from app.services import audit_service

    stories = db.query(Story).all()
    count = len(stories)
    for s in stories:
        delete_story(db, s)

    audit_service.log_event(
        db,
        action="admin_purge_all_stories",
        user_id=admin.id,
        resource_type="system",
        resource_id="all",
        detail={"purged_count": count},
    )
    return {"message": f"Successfully purged {count} stories and associated sessions."}


@router.delete("/delete-drafts")
def delete_unfinished_drafts(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    """Delete all unfinished (draft and in_progress) stories and their recordings."""
    from app.models.story import Story, StoryStatus
    from app.services.story_service import delete_story
    from app.services import audit_service

    drafts = db.query(Story).filter(
        Story.status.in_([StoryStatus.draft, StoryStatus.in_progress])
    ).all()
    count = len(drafts)
    for s in drafts:
        delete_story(db, s)

    audit_service.log_event(
        db,
        action="admin_purge_drafts",
        user_id=admin.id,
        resource_type="system",
        resource_id="drafts",
        detail={"purged_count": count},
    )
    return {"deleted_count": count, "message": f"Deleted {count} unfinished draft stories."}
