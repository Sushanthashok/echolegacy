"""Family Photos & Videos Media API — strictly isolated by family_id."""
import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session as DBSession, joinedload

from app.config import get_settings
from app.database import get_db
from app.middleware.auth_middleware import get_current_user, resolve_media_user
from app.models.family import FamilyRole
from app.models.governance import Media, MediaType
from app.models.user import User, UserRole
from app.services import family_service, storage_service, upload_guard

router = APIRouter(tags=["media"])
settings = get_settings()

MAX_MEDIA_BYTES = 50 * 1024 * 1024  # 50 MB


def _media_dir() -> str:
    os.makedirs(settings.media_storage_path, exist_ok=True)
    return settings.media_storage_path


@router.post("/families/{family_id}/media", status_code=status.HTTP_201_CREATED)
async def upload_media(
    family_id: str,
    file: UploadFile = File(...),
    story_id: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    caption: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Upload a family photo or video (active Family Members only)."""
    if current_user.role != UserRole.admin:
        if not family_service.get_active_membership(db, current_user.id, family_id):
            raise HTTPException(status_code=403, detail="You are not an active member of this family")

    data = await upload_guard.read_upload_limited(
        file, MAX_MEDIA_BYTES, empty_msg="Uploaded file is empty"
    )
    media_kind, canonical_mime, ext = upload_guard.validate_media_payload(
        data, file.content_type or ""
    )
    mtype = MediaType.photo if media_kind == "photo" else MediaType.video

    media_id = str(uuid.uuid4())
    safe_name = f"family_{family_id}_{media_id}{ext}"
    stored_ref = storage_service.save_bytes(
        key=f"media/{safe_name}",
        data=data,
        content_type=canonical_mime,
        local_dir=_media_dir(),
    )

    item = Media(
        id=media_id,
        family_id=family_id,
        story_id=story_id or None,
        uploaded_by=current_user.id,
        media_type=mtype,
        file_path=stored_ref,
        title=title.strip() if title else (file.filename or "Family Memory"),
        caption=caption.strip() if caption else None,
        mime_type=canonical_mime,
        file_size=len(data),
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {
        "id": item.id,
        "family_id": item.family_id,
        "story_id": item.story_id,
        "uploaded_by": item.uploaded_by,
        "uploader_name": current_user.name,
        "media_type": item.media_type.value,
        "title": item.title,
        "caption": item.caption,
        "mime_type": item.mime_type,
        "file_size": item.file_size,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


@router.get("/families/{family_id}/media")
def list_family_media(
    family_id: str,
    story_id: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if current_user.role != UserRole.admin:
        if not family_service.get_active_membership(db, current_user.id, family_id):
            raise HTTPException(status_code=403, detail="You are not an active member of this family")

    q = (
        db.query(Media)
        .options(joinedload(Media.uploader))
        .filter(Media.family_id == family_id)
    )
    if story_id:
        q = q.filter(Media.story_id == story_id)
    items = q.order_by(Media.created_at.desc()).offset(skip).limit(limit).all()

    return [
        {
            "id": m.id,
            "family_id": m.family_id,
            "story_id": m.story_id,
            "uploaded_by": m.uploaded_by,
            "uploader_name": m.uploader.name if m.uploader else "Member",
            "media_type": m.media_type.value if hasattr(m.media_type, "value") else m.media_type,
            "title": m.title,
            "caption": m.caption,
            "mime_type": m.mime_type,
            "file_size": m.file_size,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in items
    ]


@router.get("/media/{media_id}/file")
def get_media_file(
    media_id: str,
    user: User = Depends(resolve_media_user),
    db: DBSession = Depends(get_db),
):

    item = db.query(Media).filter(Media.id == media_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Media not found")

    if user.role != UserRole.admin:
        if not family_service.get_active_membership(db, user.id, item.family_id):
            raise HTTPException(status_code=403, detail="Access denied")

    if not storage_service.exists(item.file_path):
        raise HTTPException(status_code=404, detail="Media file missing")

    if storage_service.is_s3_ref(item.file_path):
        if settings.s3_use_presigned_urls:
            return RedirectResponse(url=storage_service.generate_presigned_url(item.file_path))
        return StreamingResponse(
            storage_service.iter_chunks(item.file_path),
            media_type=item.mime_type,
        )

    return FileResponse(path=item.file_path, media_type=item.mime_type)


@router.delete("/media/{media_id}", status_code=204)
def delete_media(
    media_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    item = db.query(Media).filter(Media.id == media_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Media not found")

    membership = family_service.get_active_membership(db, current_user.id, item.family_id)
    is_mod = bool(membership and membership.role in (FamilyRole.admin, FamilyRole.moderator))
    if item.uploaded_by != current_user.id and not is_mod and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Access denied")

    storage_service.delete_file(item.file_path)
    db.delete(item)
    db.commit()
