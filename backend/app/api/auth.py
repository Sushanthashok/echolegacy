"""Auth API: register, login, refresh, media-token, /me."""
import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.middleware.rate_limit import get_client_ip, login_limiter, register_limiter
from app.models.user import User, UserRole
from app.services import auth_service, audit_service, family_service

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ── Schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: str
    name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    role: Optional[UserRole] = None
    invite_code: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Please enter a valid email address")
        return cleaned


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    media_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    role: str
    families: list[dict] = []


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    families: list[dict] = []

    model_config = {"from_attributes": True}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = get_client_ip(request)
    register_limiter.check(client_ip)

    # Prevent unauthorized privilege escalation to admin via public self-registration
    if payload.role == UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Creating administrative accounts via public registration is not permitted",
        )
    # Default public signups to storyteller capability; specific family permissions live in FamilyMember
    assigned_role = payload.role if payload.role in (UserRole.storyteller, UserRole.family_member) else UserRole.storyteller

    if auth_service.get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = auth_service.create_user(db, payload.email, payload.name.strip(), payload.password, assigned_role)

    # Auto-join family if an invite code or token was supplied during registration
    if payload.invite_code and payload.invite_code.strip():
        try:
            family_service.join_family_by_code(db, user, payload.invite_code)
        except ValueError as e:
            # Roll back newly created user if invite code was explicitly invalid
            db.delete(user)
            db.commit()
            raise HTTPException(status_code=400, detail=str(e))

    audit_service.log_event(
        db, action="register", user_id=user.id,
        resource_type="user", resource_id=user.id,
        ip_address=client_ip,
    )
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value if hasattr(user.role, "value") else user.role,
        is_active=user.is_active,
        families=family_service.list_user_families(db, user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = get_client_ip(request)
    login_limiter.check(client_ip)

    user = auth_service.authenticate_user(db, payload.email.strip(), payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    role_val = user.role.value if hasattr(user.role, "value") else user.role
    token = auth_service.create_access_token(user.id, role_val)
    refresh_token = auth_service.create_refresh_token(user.id, role_val)
    media_token = auth_service.create_media_token(user.id)
    audit_service.log_event(
        db, action="login", user_id=user.id,
        resource_type="user", resource_id=user.id,
        ip_address=client_ip,
    )
    return TokenResponse(
        access_token=token,
        refresh_token=refresh_token,
        media_token=media_token,
        user_id=user.id,
        name=user.name,
        role=role_val,
        families=family_service.list_user_families(db, user),
    )


@router.post("/refresh")
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = auth_service.decode_token(payload.refresh_token, expected_type="refresh")
    if not decoded or "sub" not in decoded:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = auth_service.get_user_by_id(db, decoded["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    role_val = user.role.value if hasattr(user.role, "value") else user.role
    return {
        "access_token": auth_service.create_access_token(user.id, role_val),
        "refresh_token": auth_service.create_refresh_token(user.id, role_val),
        "media_token": auth_service.create_media_token(user.id),
        "token_type": "bearer",
    }


@router.get("/media-token")
def get_media_token(current_user: User = Depends(get_current_user)):
    """Mint a short-lived token strictly scoped to audio/media URL playback."""
    return {
        "media_token": auth_service.create_media_token(current_user.id),
        "expires_in": settings.media_token_expire_seconds,
    }


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role.value if hasattr(current_user.role, "value") else current_user.role,
        is_active=current_user.is_active,
        families=family_service.list_user_families(db, current_user),
    )
