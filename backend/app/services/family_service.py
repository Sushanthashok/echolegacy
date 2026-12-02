"""
Family service — family creation, membership verification, invite codes & invitations.
"""
import re
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session as DBSession, joinedload

from app.models.family import (
    Family,
    FamilyMember,
    FamilyRole,
    Invitation,
    InvitationStatus,
    MembershipStatus,
)
from app.models.user import User


def _generate_invite_code(family_name: str, db: DBSession) -> str:
    """Generate a unique human-friendly invite code like KUMAR-7K4P."""
    prefix = re.sub(r"[^A-Za-z0-9]", "", family_name.upper())[:6] or "FAMILY"
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(10):
        suffix = "".join(secrets.choice(alphabet) for _ in range(4))
        code = f"{prefix}-{suffix}"
        if not db.query(Family).filter(Family.invite_code == code).first():
            return code
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def create_family(
    db: DBSession,
    user: User,
    name: str,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> tuple[Family, FamilyMember]:
    """Create a new independent family space and make creator the Family Administrator."""
    code = _generate_invite_code(name, db)
    family = Family(
        name=name.strip(),
        description=description.strip() if description else None,
        location=location.strip() if location else None,
        invite_code=code,
        created_by=user.id,
    )
    db.add(family)
    db.flush()

    member = FamilyMember(
        family_id=family.id,
        user_id=user.id,
        role=FamilyRole.admin,
        is_primary_owner=True,
        status=MembershipStatus.active,
    )
    db.add(member)

    if not user.family_id:
        user.family_id = family.id

    db.commit()
    db.refresh(family)
    db.refresh(member)
    return family, member


def get_active_membership(db: DBSession, user_id: str, family_id: str) -> Optional[FamilyMember]:
    """Return active FamilyMember record or None."""
    if not family_id:
        return None
    return (
        db.query(FamilyMember)
        .filter(
            FamilyMember.family_id == family_id,
            FamilyMember.user_id == user_id,
            FamilyMember.status == MembershipStatus.active,
        )
        .first()
    )


def get_user_family_ids(db: DBSession, user_id: str) -> list[str]:
    """Return all active family_ids the user belongs to."""
    rows = (
        db.query(FamilyMember.family_id)
        .filter(
            FamilyMember.user_id == user_id,
            FamilyMember.status == MembershipStatus.active,
        )
        .all()
    )
    return [r[0] for r in rows]


def list_user_families(db: DBSession, user: User) -> list[dict]:
    """List every family the user belongs to along with their role and member count."""
    memberships = (
        db.query(FamilyMember)
        .options(joinedload(FamilyMember.family))
        .filter(
            FamilyMember.user_id == user.id,
            FamilyMember.status == MembershipStatus.active,
        )
        .order_by(FamilyMember.joined_at.asc())
        .all()
    )
    family_ids = [m.family_id for m in memberships if m.family]
    counts_by_family: dict[str, int] = {}
    if family_ids:
        count_rows = (
            db.query(FamilyMember.family_id, func.count(FamilyMember.id))
            .filter(
                FamilyMember.family_id.in_(family_ids),
                FamilyMember.status == MembershipStatus.active,
            )
            .group_by(FamilyMember.family_id)
            .all()
        )
        counts_by_family = {fid: cnt for fid, cnt in count_rows}

    results = []
    for m in memberships:
        fam = m.family
        if not fam:
            continue
        results.append({
            "id": fam.id,
            "name": fam.name,
            "description": fam.description,
            "location": fam.location,
            "invite_code": fam.invite_code if m.role == FamilyRole.admin else None,
            "my_role": m.role.value if hasattr(m.role, "value") else m.role,
            "is_primary_owner": bool(m.is_primary_owner),
            "member_count": counts_by_family.get(fam.id, 0),
            "created_at": fam.created_at.isoformat() if fam.created_at else None,
        })
    return results


def preview_invite(db: DBSession, code_or_token: str) -> Optional[dict]:
    """Preview which family an invite code or token belongs to."""
    cleaned = code_or_token.strip()
    inv = (
        db.query(Invitation)
        .filter(Invitation.token == cleaned, Invitation.status == InvitationStatus.pending)
        .first()
    )
    if inv and inv.family:
        if inv.expires_at and inv.expires_at < datetime.utcnow():
            return None
        return {
            "family_id": inv.family.id,
            "family_name": inv.family.name,
            "description": inv.family.description,
            "role": inv.role.value if hasattr(inv.role, "value") else inv.role,
            "type": "invitation",
        }

    fam = db.query(Family).filter(Family.invite_code == cleaned.upper()).first()
    if fam:
        return {
            "family_id": fam.id,
            "family_name": fam.name,
            "description": fam.description,
            "role": FamilyRole.member.value,
            "type": "invite_code",
        }
    return None


def join_family_by_code(db: DBSession, user: User, code_or_token: str) -> tuple[Family, FamilyMember]:
    """Join an existing family using either an invitation token or a family invite code."""
    cleaned = code_or_token.strip()
    if not cleaned:
        raise ValueError("Invite code or token is required")

    # 1. Check direct invitation token first
    inv = (
        db.query(Invitation)
        .filter(Invitation.token == cleaned, Invitation.status == InvitationStatus.pending)
        .first()
    )
    if inv:
        if inv.expires_at and inv.expires_at < datetime.utcnow():
            raise ValueError("This invitation link has expired")
        if inv.invited_email and inv.invited_email.lower() != user.email.lower():
            raise ValueError("This invitation was issued for a different email address")

        existing = (
            db.query(FamilyMember)
            .filter(FamilyMember.family_id == inv.family_id, FamilyMember.user_id == user.id)
            .first()
        )
        if existing:
            existing.status = MembershipStatus.active
            member = existing
        else:
            member = FamilyMember(
                family_id=inv.family_id,
                user_id=user.id,
                role=inv.role,
                is_primary_owner=False,
                status=MembershipStatus.active,
            )
            db.add(member)

        inv.status = InvitationStatus.accepted
        if not user.family_id:
            user.family_id = inv.family_id
        db.commit()
        db.refresh(member)
        return inv.family, member

    # 2. Check family invite code
    fam = db.query(Family).filter(Family.invite_code == cleaned.upper()).first()
    if not fam:
        raise ValueError("Invalid family invite code or invitation link")

    existing = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == fam.id, FamilyMember.user_id == user.id)
        .first()
    )
    if existing:
        if existing.status == MembershipStatus.removed:
            raise ValueError("You no longer have access to this family")
        existing.status = MembershipStatus.active
        db.commit()
        db.refresh(existing)
        return fam, existing

    member = FamilyMember(
        family_id=fam.id,
        user_id=user.id,
        role=FamilyRole.member,
        is_primary_owner=False,
        status=MembershipStatus.active,
    )
    db.add(member)
    if not user.family_id:
        user.family_id = fam.id
    db.commit()
    db.refresh(member)
    return fam, member


def create_invitation(
    db: DBSession,
    family_id: str,
    invited_by: User,
    invited_email: Optional[str] = None,
    role: FamilyRole = FamilyRole.member,
) -> Invitation:
    """Create a family invitation link/token (Family Administrator only)."""
    inv = Invitation(
        family_id=family_id,
        invited_by=invited_by.id,
        invited_email=invited_email.lower().strip() if invited_email else None,
        role=role,
        token=secrets.token_urlsafe(24),
        status=InvitationStatus.pending,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def regenerate_invite_code(db: DBSession, family: Family) -> str:
    """Rotate the family invite code."""
    family.invite_code = _generate_invite_code(family.name, db)
    db.commit()
    db.refresh(family)
    return family.invite_code


def ensure_demo_family_migration(db: DBSession) -> None:
    """
    Idempotently migrate legacy fam_nair_01 demo users into a real Family record
    so existing demo data keeps working under strict multi-family isolation.
    """
    legacy_users = db.query(User).filter(User.family_id == "fam_nair_01").all()
    if not legacy_users:
        return

    fam = db.query(Family).filter(Family.id == "fam_nair_01").first()
    if not fam:
        # Pick Parvati (or first storyteller) as creator / primary owner
        creator = next((u for u in legacy_users if "parvati" in u.email.lower()), legacy_users[0])
        fam = Family(
            id="fam_nair_01",
            name="Nair Family",
            description="Oral histories, childhood memories, and traditions of the Nair family.",
            location="Kerala & Mumbai",
            invite_code="NAIR-DEMO",
            created_by=creator.id,
        )
        db.add(fam)
        db.flush()

    for u in legacy_users:
        exists = (
            db.query(FamilyMember)
            .filter(FamilyMember.family_id == fam.id, FamilyMember.user_id == u.id)
            .first()
        )
        if not exists:
            is_owner = "parvati" in u.email.lower()
            role = FamilyRole.admin if is_owner else FamilyRole.member
            db.add(
                FamilyMember(
                    family_id=fam.id,
                    user_id=u.id,
                    role=role,
                    is_primary_owner=is_owner,
                    status=MembershipStatus.active,
                )
            )
    db.commit()
