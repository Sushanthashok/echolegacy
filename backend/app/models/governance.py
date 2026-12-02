"""ModerationLog, Notification, and Media models for Phase 2 family governance & memories."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class MediaType(str, PyEnum):
    photo = "photo"
    video = "video"


class ModerationLog(Base):
    __tablename__ = "moderation_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    story_id = Column(String, nullable=True, index=True)
    story_title = Column(String, nullable=True)
    action = Column(String, nullable=False)  # hide | trash | restore | request_review | permanent_delete
    action_by = Column(String, ForeignKey("users.id"), nullable=False)
    reason = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    actor = relationship("User", foreign_keys=[action_by])


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_read_created", "user_id", "read_status", "created_at"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    family_id = Column(String, ForeignKey("families.id"), nullable=True, index=True)
    story_id = Column(String, nullable=True)
    message = Column(Text, nullable=False)
    read_status = Column(Boolean, default=False, server_default="0", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Media(Base):
    __tablename__ = "media"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    story_id = Column(String, ForeignKey("stories.id"), nullable=True, index=True)
    uploaded_by = Column(String, ForeignKey("users.id"), nullable=False)
    media_type = Column(Enum(MediaType), nullable=False)
    file_path = Column(String, nullable=False)
    title = Column(String, nullable=True)
    caption = Column(Text, nullable=True)
    mime_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    uploader = relationship("User", foreign_keys=[uploaded_by])


class Comment(Base):
    __tablename__ = "comments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    story_id = Column(String, ForeignKey("stories.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    author = relationship("User", foreign_keys=[user_id])


class Report(Base):
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    story_id = Column(String, ForeignKey("stories.id"), nullable=False, index=True)
    reported_by = Column(String, ForeignKey("users.id"), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="open")  # open | resolved | dismissed
    resolved_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    reporter = relationship("User", foreign_keys=[reported_by])


class FamilyMilestone(Base):
    __tablename__ = "family_milestones"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False, default="Milestone")  # Birth | Marriage | Education | Achievement | Migration | Tradition | Milestone
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class FamilyTreeNode(Base):
    __tablename__ = "family_tree_nodes"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String, ForeignKey("families.id"), nullable=False, index=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    relationship_label = Column(String, nullable=False)  # e.g. Grandfather, Mother, Daughter
    generation_level = Column(Integer, nullable=False, default=0)  # -2 Grandparents, -1 Parents, 0 Self/Siblings, 1 Children
    birth_year = Column(String, nullable=True)
    spouse_name = Column(String, nullable=True)
    parent_node_id = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
