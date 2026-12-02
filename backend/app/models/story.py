"""Story and StorySegment models."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Index,
    Integer, Float, String, Text, Enum
)
from sqlalchemy.orm import relationship

from app.database import Base


class StoryPermission(str, PyEnum):
    private = "private"
    selected_family = "selected_family"
    all_family = "all_family"


class StoryStatus(str, PyEnum):
    draft = "draft"
    in_progress = "in_progress"
    completed = "completed"
    published = "published"


class ModerationStatus(str, PyEnum):
    active = "active"
    hidden = "hidden"
    trashed = "trashed"
    review_requested = "review_requested"


class Story(Base):
    __tablename__ = "stories"
    __table_args__ = (
        Index("ix_stories_fam_status_mod", "family_id", "status", "moderation_status"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    storyteller_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    family_id = Column(String, nullable=True, index=True)

    # Content
    title = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    full_transcript = Column(Text, nullable=True)

    # Enrichment metadata (stored as JSON strings for SQLite compat)
    keywords = Column(Text, nullable=True)       # JSON array string
    themes = Column(Text, nullable=True)          # JSON array string
    people = Column(Text, nullable=True)          # JSON: [{name, relationship}]
    places = Column(Text, nullable=True)          # JSON array string
    timeline_year = Column(String, nullable=True)
    timeline_confidence = Column(String, nullable=True)
    life_stage = Column(String, nullable=True)  # childhood | family | work | migration | traditions | lessons | education | marriage

    # Audio
    audio_path = Column(String, nullable=True)
    audio_encrypted = Column(Boolean, default=False)
    duration_seconds = Column(Float, nullable=True)

    # Status & permissions
    status = Column(Enum(StoryStatus), default=StoryStatus.draft)
    permission = Column(Enum(StoryPermission), default=StoryPermission.private)

    # Moderation & recoverable trash
    moderation_status = Column(Enum(ModerationStatus), default=ModerationStatus.active, server_default="active", nullable=False)
    moderation_reason = Column(Text, nullable=True)
    moderated_by = Column(String, nullable=True)
    moderated_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # Enrichment state
    enrichment_reviewed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    storyteller = relationship("User", back_populates="stories", foreign_keys=[storyteller_id])
    segments = relationship("StorySegment", back_populates="story", cascade="all, delete-orphan")
    sessions = relationship("InterviewSession", back_populates="story", cascade="all, delete-orphan")
    allowed_users = relationship("StoryAccess", back_populates="story", cascade="all, delete-orphan")


class StorySegment(Base):
    """A timed transcript segment from Whisper."""
    __tablename__ = "story_segments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    story_id = Column(String, ForeignKey("stories.id"), nullable=False, index=True)
    segment_index = Column(Integer, nullable=False)
    start_sec = Column(Float, nullable=False)
    end_sec = Column(Float, nullable=False)
    text = Column(Text, nullable=False)
    edited_text = Column(Text, nullable=True)   # user-corrected version

    story = relationship("Story", back_populates="segments")


class StoryAccess(Base):
    """Tracks which users can access a 'selected_family' story."""
    __tablename__ = "story_access"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    story_id = Column(String, ForeignKey("stories.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)

    story = relationship("Story", back_populates="allowed_users")
