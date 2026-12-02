"""AuditLog model — records every significant action."""
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=True)  # None for anonymous
    action = Column(String, nullable=False)      # e.g. "login", "create_story", "delete_story"
    resource_type = Column(String, nullable=True)  # "story" | "session" | "user"
    resource_id = Column(String, nullable=True)
    detail = Column(Text, nullable=True)           # JSON extra info
    ip_address = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="audit_logs")
