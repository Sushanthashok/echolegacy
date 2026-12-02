"""FastAPI dependency: get the current authenticated user from Bearer or scoped media token."""
from typing import Optional

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.services import auth_service

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = auth_service.decode_token(credentials.credentials, expected_type="access")
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = auth_service.get_user_by_id(db, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials:
        return None
    payload = auth_service.decode_token(credentials.credentials, expected_type="access")
    if not payload or "sub" not in payload:
        return None
    user = auth_service.get_user_by_id(db, payload["sub"])
    return user if user and user.is_active else None


def resolve_media_user(
    token: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> User:
    """
    Authenticate media/audio playback requests via Authorization Bearer header
    or a short-lived scoped ?token= (type='media'). Rejects full access/refresh JWTs in query URLs.
    """
    if current_user:
        return current_user
    if token:
        payload = auth_service.decode_token(token, expected_type="media")
        if payload and "sub" in payload:
            user = auth_service.get_user_by_id(db, payload["sub"])
            if user and user.is_active:
                return user
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def require_role(*roles: UserRole):
    """Factory: returns a dependency that checks the user has one of the given roles."""
    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return checker


require_storyteller = require_role(UserRole.storyteller, UserRole.admin)
require_admin = require_role(UserRole.admin)
