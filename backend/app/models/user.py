"""User model with roles."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, String, Enum
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, PyEnum):
    storyteller = "storyteller"
    family_member = "family_member"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.family_member)
    password_hash = Column(String, nullable=False)
    family_id = Column(String, nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    stories = relationship("Story", back_populates="storyteller", foreign_keys="Story.storyteller_id")
    sessions = relationship("InterviewSession", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")
    memberships = relationship("FamilyMember", back_populates="user", cascade="all, delete-orphan")
