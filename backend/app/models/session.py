"""InterviewSession and SessionAnswer models."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, Boolean, Enum
from sqlalchemy.orm import relationship

from app.database import Base


class SessionStatus(str, PyEnum):
    pending_consent = "pending_consent"
    active = "active"
    paused = "paused"
    completed = "completed"
    abandoned = "abandoned"


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    story_id = Column(String, ForeignKey("stories.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    status = Column(Enum(SessionStatus), default=SessionStatus.pending_consent)
    current_question = Column(Text, nullable=True)
    life_stage = Column(String, nullable=True)   # childhood | family | work | migration | traditions | lessons

    # Consent
    consent_recorded = Column(Boolean, default=False)
    consent_recorded_at = Column(DateTime, nullable=True)

    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    story = relationship("Story", back_populates="sessions")
    user = relationship("User", back_populates="sessions")
    answers = relationship("SessionAnswer", back_populates="session", cascade="all, delete-orphan")


class SessionAnswer(Base):
    """One recorded answer (audio → transcript) in an interview session."""
    __tablename__ = "session_answers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False, index=True)
    answer_index = Column(Integer, nullable=False)

    question = Column(Text, nullable=False)
    audio_path = Column(String, nullable=True)
    transcript = Column(Text, nullable=True)
    skipped = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("InterviewSession", back_populates="answers")
