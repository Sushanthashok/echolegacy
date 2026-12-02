"""Family, FamilyMember, and Invitation models for multi-family isolation."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class FamilyRole(str, PyEnum):
    admin = "admin"
    moderator = "moderator"
    member = "member"


class MembershipStatus(str, PyEnum):
    active = "active"
    pending = "pending"
    removed = "removed"


class InvitationStatus(str, PyEnum):
    pending = "pending"
    accepted = "accepted"
    revoked = "revoked"


class Family(Base):
    __tablename__ = "families"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    invite_code = Column(String, unique=True, nullable=False, index=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    members = relationship("FamilyMember", back_populates="family", cascade="all, delete-orphan")
    invitations = relationship("Invitation", back_populates="family", cascade="all, delete-orphan")


class FamilyMember(Base):
    __tablename__ = "family_members"
    __table_args__ = (
        UniqueConstraint("family_id", "user_id", name="uq_family_member_user"),
        Index("ix_family_members_fam_status", "family_id", "status"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(Enum(FamilyRole), nullable=False, default=FamilyRole.member)
    is_primary_owner = Column(Boolean, default=False)
    status = Column(Enum(MembershipStatus), nullable=False, default=MembershipStatus.active)
    joined_at = Column(DateTime, default=datetime.utcnow)

    family = relationship("Family", back_populates="members")
    user = relationship("User", back_populates="memberships")


class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    invited_by = Column(String, ForeignKey("users.id"), nullable=False)
    invited_email = Column(String, nullable=True, index=True)
    role = Column(Enum(FamilyRole), nullable=False, default=FamilyRole.member)
    token = Column(String, unique=True, nullable=False, index=True)
    status = Column(Enum(InvitationStatus), nullable=False, default=InvitationStatus.pending)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    family = relationship("Family", back_populates="invitations")
