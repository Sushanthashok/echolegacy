"""Audit log service — write structured audit events."""
import json
from typing import Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def log_event(
    db: Session,
    action: str,
    user_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    detail: Optional[dict] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail=json.dumps(detail) if detail else None,
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
    return entry


def get_audit_log(db: Session, limit: int = 100, offset: int = 0):
    return (
        db.query(AuditLog)
        .order_by(AuditLog.timestamp.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
