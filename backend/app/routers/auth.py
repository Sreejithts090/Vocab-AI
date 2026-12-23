from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    ensure_utc,
    get_current_user,
    hash_password,
    hash_token,
    token_hashes_match,
    verify_password,
)
from app.models.goal import LearningGoal
from app.models.user import RefreshToken, User
from app.schemas.auth import (
    FCMTokenRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _issue_token_pair(
    *,
    db: Session,
    user: User,
    request: Request,
    family_id: uuid.UUID | None = None,
) -> tuple[TokenResponse, RefreshToken]:
    token_family = family_id or uuid.uuid4()
    access_token, _ = create_access_token(user.id)
    raw_refresh, _, refresh_expires_at = create_refresh_token(user.id, token_family)
    user_agent = (request.headers.get("user-agent") or "")[:255] or None

    db_refresh = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        family_id=token_family,
        expires_at=refresh_expires_at,
        user_agent=user_agent,
    )
    db.add(db_refresh)
    db.flush()

    response = TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )
    return response, db_refresh


def _revoke_token_family(db: Session, family_id: uuid.UUID) -> None:
    now = datetime.now(timezone.utc)
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
@limiter.limit(settings.rate_limit_auth)
def register(
    request: Request,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    existing = db.execute(
        select(User.id).where(User.email == payload.email)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    goal = LearningGoal(user_id=user.id)
    db.add(goal)

    token_response, _ = _issue_token_pair(db=db, user=user, request=request)
    db.commit()
    return token_response


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and issue access + refresh tokens",
)
@limiter.limit(settings.rate_limit_auth)
def login(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_response, _ = _issue_token_pair(db=db, user=user, request=request)
    db.commit()
    return token_response


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate a valid refresh token and issue a new token pair",
)
@limiter.limit(settings.rate_limit_auth)
def refresh_tokens(
    request: Request,
    payload: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    user_id = uuid.UUID(str(decoded["sub"]))
    token_hash = hash_token(payload.refresh_token)

    stored_token = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if stored_token is None or not token_hashes_match(payload.refresh_token, stored_token.token_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    now = datetime.now(timezone.utc)

    # Reuse detection: if an already-revoked refresh token is replayed, revoke the entire family.
    if stored_token.revoked_at is not None:
        _revoke_token_family(db, stored_token.family_id)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if ensure_utc(stored_token.expires_at) <= now:
        stored_token.revoked_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.execute(
        select(User).where(User.id == user_id, User.is_active.is_(True))
    ).scalar_one_or_none()
    if user is None or stored_token.user_id != user.id:
        _revoke_token_family(db, stored_token.family_id)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_response, new_db_token = _issue_token_pair(
        db=db,
        user=user,
        request=request,
        family_id=stored_token.family_id,
    )
    stored_token.revoked_at = now
    stored_token.replaced_by_id = new_db_token.id
    db.commit()
    return token_response


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke refresh token session",
)
@limiter.limit(settings.rate_limit_auth)
def logout(
    request: Request,
    payload: LogoutRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    if payload.refresh_token:
        token_hash = hash_token(payload.refresh_token)
        stored_token = db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        ).scalar_one_or_none()
        if stored_token is not None:
            _revoke_token_family(db, stored_token.family_id)
            db.commit()
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.put(
    "/fcm-token",
    response_model=MessageResponse,
    summary="Register or update device FCM push notification token",
)
def update_fcm_token(
    payload: FCMTokenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    current_user.fcm_token = payload.fcm_token.strip()
    db.add(current_user)
    db.commit()
    return MessageResponse(message="Notification token updated.")
