"""Families API — create families, join via invite code, manage invitations and members."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.middleware.rate_limit import get_client_ip, invite_limiter
from app.models.family import Family, FamilyMember, FamilyRole, Invitation, InvitationStatus, MembershipStatus
from app.models.governance import Comment, FamilyMilestone, FamilyTreeNode, Media, ModerationLog, Notification, Report
from app.models.story import Story, StoryAccess, StoryPermission
from app.models.user import User, UserRole
from app.services import audit_service, family_service, storage_service

router = APIRouter(prefix="/families", tags=["families"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateFamilyRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    location: Optional[str] = Field(None, max_length=120)


class JoinFamilyRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=120)


class CreateInvitationRequest(BaseModel):
    invited_email: Optional[str] = None
    role: FamilyRole = FamilyRole.member


class UpdateFamilyRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    location: Optional[str] = Field(None, max_length=120)


class UpdateMemberRoleRequest(BaseModel):
    role: FamilyRole


class TransferOwnershipRequest(BaseModel):
    new_owner_user_id: str


# ── Helpers ───────────────────────────────────────────────────────────────────

def _require_family_member(db: DBSession, family_id: str, user: User) -> tuple[Family, FamilyMember]:
    fam = db.query(Family).filter(Family.id == family_id).first()
    if not fam:
        raise HTTPException(status_code=404, detail="Family not found")
    member = family_service.get_active_membership(db, user.id, family_id)
    if not member:
        raise HTTPException(status_code=403, detail="You are not a member of this family")
    return fam, member


def _require_family_admin(db: DBSession, family_id: str, user: User) -> tuple[Family, FamilyMember]:
    fam, member = _require_family_member(db, family_id, user)
    if member.role != FamilyRole.admin:
        raise HTTPException(status_code=403, detail="Family Administrator permissions required")
    return fam, member


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/my")
def list_my_families(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """List all families the authenticated user belongs to."""
    return family_service.list_user_families(db, current_user)


@router.get("/invite-preview/{code}")
def preview_invite(code: str, request: Request, db: DBSession = Depends(get_db)):
    """Public preview of a family invite code or invitation link."""
    invite_limiter.check(f"preview:{get_client_ip(request)}")
    info = family_service.preview_invite(db, code)
    if not info:
        raise HTTPException(status_code=404, detail="Invalid or expired invite code")
    return info


@router.post("", status_code=status.HTTP_201_CREATED)
def create_family(
    payload: CreateFamilyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Create a new independent family archive; creator becomes Family Administrator."""
    fam, member = family_service.create_family(
        db,
        current_user,
        name=payload.name,
        description=payload.description,
        location=payload.location,
    )
    audit_service.log_event(
        db,
        action="create_family",
        user_id=current_user.id,
        resource_type="family",
        resource_id=fam.id,
        detail={"family_name": fam.name},
        ip_address=get_client_ip(request),
    )
    return {
        "id": fam.id,
        "name": fam.name,
        "description": fam.description,
        "location": fam.location,
        "invite_code": fam.invite_code,
        "my_role": member.role.value,
        "is_primary_owner": bool(member.is_primary_owner),
        "member_count": 1,
        "created_at": fam.created_at.isoformat() if fam.created_at else None,
    }


@router.post("/join")
def join_family(
    payload: JoinFamilyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Join an existing family via invite code or invitation token."""
    invite_limiter.check(f"join:{current_user.id}:{get_client_ip(request)}")
    try:
        fam, member = family_service.join_family_by_code(db, current_user, payload.code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    audit_service.log_event(
        db,
        action="join_family",
        user_id=current_user.id,
        resource_type="family",
        resource_id=fam.id,
        detail={"family_name": fam.name},
        ip_address=get_client_ip(request),
    )
    member_count = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == fam.id, FamilyMember.status == MembershipStatus.active)
        .count()
    )
    return {
        "id": fam.id,
        "name": fam.name,
        "description": fam.description,
        "location": fam.location,
        "invite_code": fam.invite_code if member.role == FamilyRole.admin else None,
        "my_role": member.role.value if hasattr(member.role, "value") else member.role,
        "is_primary_owner": bool(member.is_primary_owner),
        "member_count": member_count,
        "created_at": fam.created_at.isoformat() if fam.created_at else None,
    }


@router.get("/{family_id}")
def get_family(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    fam, member = _require_family_member(db, family_id, current_user)
    member_count = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == fam.id, FamilyMember.status == MembershipStatus.active)
        .count()
    )
    return {
        "id": fam.id,
        "name": fam.name,
        "description": fam.description,
        "location": fam.location,
        "invite_code": fam.invite_code if member.role == FamilyRole.admin else None,
        "my_role": member.role.value if hasattr(member.role, "value") else member.role,
        "is_primary_owner": bool(member.is_primary_owner),
        "member_count": member_count,
        "created_at": fam.created_at.isoformat() if fam.created_at else None,
    }


@router.get("/{family_id}/members")
def list_family_members(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """List active members of the family (members only)."""
    _require_family_member(db, family_id, current_user)
    members = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == family_id, FamilyMember.status == MembershipStatus.active)
        .order_by(FamilyMember.joined_at.asc())
        .all()
    )
    return [
        {
            "id": m.id,
            "user_id": m.user_id,
            "name": m.user.name if m.user else "Unknown",
            "email": m.user.email if m.user else "",
            "role": m.role.value if hasattr(m.role, "value") else m.role,
            "is_primary_owner": bool(m.is_primary_owner),
            "joined_at": m.joined_at.isoformat() if m.joined_at else None,
        }
        for m in members
    ]


@router.post("/{family_id}/invitations", status_code=status.HTTP_201_CREATED)
def create_invitation(
    family_id: str,
    payload: CreateInvitationRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Create an invitation link/token for a relative (Family Administrator only)."""
    fam, _ = _require_family_admin(db, family_id, current_user)
    inv = family_service.create_invitation(
        db,
        family_id=fam.id,
        invited_by=current_user,
        invited_email=payload.invited_email,
        role=payload.role,
    )
    audit_service.log_event(
        db,
        action="create_invitation",
        user_id=current_user.id,
        resource_type="invitation",
        resource_id=inv.id,
        detail={"family_id": fam.id, "invited_email": inv.invited_email},
        ip_address=get_client_ip(request),
    )
    return {
        "id": inv.id,
        "family_id": inv.family_id,
        "invited_email": inv.invited_email,
        "role": inv.role.value if hasattr(inv.role, "value") else inv.role,
        "token": inv.token,
        "status": inv.status.value if hasattr(inv.status, "value") else inv.status,
        "expires_at": inv.expires_at.isoformat() if inv.expires_at else None,
        "created_at": inv.created_at.isoformat() if inv.created_at else None,
    }


@router.get("/{family_id}/invitations")
def list_invitations(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """List family invitations (Family Administrator only)."""
    _require_family_admin(db, family_id, current_user)
    invs = (
        db.query(Invitation)
        .filter(Invitation.family_id == family_id)
        .order_by(Invitation.created_at.desc())
        .all()
    )
    return [
        {
            "id": i.id,
            "invited_email": i.invited_email,
            "role": i.role.value if hasattr(i.role, "value") else i.role,
            "token": i.token,
            "status": i.status.value if hasattr(i.status, "value") else i.status,
            "expires_at": i.expires_at.isoformat() if i.expires_at else None,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        }
        for i in invs
    ]


@router.delete("/{family_id}/invitations/{invitation_id}", status_code=204)
def revoke_invitation(
    family_id: str,
    invitation_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    _require_family_admin(db, family_id, current_user)
    inv = (
        db.query(Invitation)
        .filter(Invitation.id == invitation_id, Invitation.family_id == family_id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invitation not found")
    inv.status = InvitationStatus.revoked
    db.commit()


@router.post("/{family_id}/rotate-code")
def rotate_invite_code(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Generate a new family invite code (invalidating the previous code)."""
    fam, _ = _require_family_admin(db, family_id, current_user)
    new_code = family_service.regenerate_invite_code(db, fam)
    return {"invite_code": new_code}


@router.patch("/{family_id}")
def update_family(
    family_id: str,
    payload: UpdateFamilyRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Update family details (Family Administrator only)."""
    fam, member = _require_family_admin(db, family_id, current_user)
    if payload.name is not None:
        fam.name = payload.name.strip()
    if payload.description is not None:
        fam.description = payload.description.strip()
    if payload.location is not None:
        fam.location = payload.location.strip()
    db.commit()
    db.refresh(fam)
    return {
        "id": fam.id,
        "name": fam.name,
        "description": fam.description,
        "location": fam.location,
        "invite_code": fam.invite_code,
        "my_role": member.role.value,
        "is_primary_owner": bool(member.is_primary_owner),
    }


@router.patch("/{family_id}/members/{target_user_id}/role")
def update_member_role(
    family_id: str,
    target_user_id: str,
    payload: UpdateMemberRoleRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Promote or demote a family member's role (Family Administrator only)."""
    _require_family_admin(db, family_id, current_user)
    target = family_service.get_active_membership(db, target_user_id, family_id)
    if not target:
        raise HTTPException(status_code=404, detail="Family member not found")
    if target.is_primary_owner and payload.role != FamilyRole.admin:
        raise HTTPException(status_code=400, detail="Transfer primary ownership before changing the primary owner's role")
    target.role = payload.role
    db.commit()
    audit_service.log_event(
        db,
        action="update_family_member_role",
        user_id=current_user.id,
        resource_type="family_member",
        resource_id=target.id,
        detail={"family_id": family_id, "target_user_id": target_user_id, "new_role": payload.role.value},
        ip_address=get_client_ip(request),
    )
    return {"user_id": target_user_id, "role": target.role.value}


@router.delete("/{family_id}/members/{target_user_id}", status_code=204)
def remove_family_member(
    family_id: str,
    target_user_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Remove a member from the family (Family Administrator only)."""
    _require_family_admin(db, family_id, current_user)
    target = family_service.get_active_membership(db, target_user_id, family_id)
    if not target:
        raise HTTPException(status_code=404, detail="Family member not found")
    if target.is_primary_owner:
        raise HTTPException(status_code=400, detail="Cannot remove the primary owner; transfer ownership first")
    target.status = MembershipStatus.removed
    db.commit()
    audit_service.log_event(
        db,
        action="remove_family_member",
        user_id=current_user.id,
        resource_type="family_member",
        resource_id=target.id,
        detail={"family_id": family_id, "target_user_id": target_user_id},
        ip_address=get_client_ip(request),
    )


@router.post("/{family_id}/transfer-ownership")
def transfer_primary_ownership(
    family_id: str,
    payload: TransferOwnershipRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Legacy transfer: primary owner passes ownership to another active family member."""
    _, actor_member = _require_family_admin(db, family_id, current_user)
    if not actor_member.is_primary_owner:
        raise HTTPException(status_code=403, detail="Only the primary owner can transfer ownership")
    if payload.new_owner_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You are already the primary owner")
    target = family_service.get_active_membership(db, payload.new_owner_user_id, family_id)
    if not target:
        raise HTTPException(status_code=404, detail="Target member not found in this family")

    actor_member.is_primary_owner = False
    target.is_primary_owner = True
    target.role = FamilyRole.admin
    db.commit()
    audit_service.log_event(
        db,
        action="transfer_family_ownership",
        user_id=current_user.id,
        resource_type="family",
        resource_id=family_id,
        detail={"new_owner_user_id": payload.new_owner_user_id},
        ip_address=get_client_ip(request),
    )
    return {"ok": True, "new_owner_user_id": payload.new_owner_user_id}


@router.delete("/{family_id}", status_code=204)
def delete_family(
    family_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Delete a family space (Primary Owner or Platform Admin only)."""
    fam = db.query(Family).filter(Family.id == family_id).first()
    if not fam:
        raise HTTPException(status_code=404, detail="Family not found")

    if current_user.role != UserRole.admin:
        member = family_service.get_active_membership(db, current_user.id, family_id)
        if not member or not member.is_primary_owner:
            raise HTTPException(
                status_code=403,
                detail="Only the Primary Owner or Platform Admin can delete a family space",
            )

    family_name = fam.name

    # Delete stored media files and DB records belonging to this family
    media_items = db.query(Media).filter(Media.family_id == family_id).all()
    for item in media_items:
        storage_service.delete_file(item.file_path)
        db.delete(item)

    db.query(Comment).filter(Comment.family_id == family_id).delete(synchronize_session=False)
    db.query(Report).filter(Report.family_id == family_id).delete(synchronize_session=False)
    db.query(ModerationLog).filter(ModerationLog.family_id == family_id).delete(synchronize_session=False)
    db.query(Notification).filter(Notification.family_id == family_id).delete(synchronize_session=False)
    db.query(FamilyMilestone).filter(FamilyMilestone.family_id == family_id).delete(synchronize_session=False)
    db.query(FamilyTreeNode).filter(FamilyTreeNode.family_id == family_id).delete(synchronize_session=False)

    # Detach family stories back to storyteller's private archive (preserving original audio)
    fam_stories = db.query(Story).filter(Story.family_id == family_id).all()
    for s in fam_stories:
        db.query(StoryAccess).filter(StoryAccess.story_id == s.id).delete(synchronize_session=False)
        s.family_id = None
        s.permission = StoryPermission.private

    # Clear legacy User.family_id references
    db.query(User).filter(User.family_id == family_id).update({User.family_id: None}, synchronize_session=False)

    db.delete(fam)
    db.commit()

    audit_service.log_event(
        db,
        action="delete_family",
        user_id=current_user.id,
        resource_type="family",
        resource_id=family_id,
        detail={"family_name": family_name},
        ip_address=get_client_ip(request),
    )
