"""
Auth Router — Google Sign-In + JWT

Production-grade authentication with:
- Google ID token verification
- JWT access tokens (1h) + refresh tokens (30d, rotated)
- No dev-mode bypasses
"""

import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger, settings
from src.api.deps import get_db, get_current_user_id
from src.db.models import User, RefreshToken, Speaker

logger = get_logger(__name__)

router = APIRouter()


# ===========================================
# Schemas
# ===========================================

class GoogleAuthRequest(BaseModel):
    id_token: str = Field(..., min_length=1, description="Google ID token from mobile SDK")


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1, description="Refresh token")


class UserResponse(BaseModel):
    id: str
    name: str
    email: Optional[str] = None
    profile_picture_url: Optional[str] = None
    is_enrolled: bool = False

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


# ===========================================
# Token Helpers
# ===========================================

def _create_access_token(user_id: str) -> str:
    """Create a JWT access token."""
    now = time.time()
    payload = {
        "user_id": user_id,
        "sub": user_id,
        "iat": now,
        "exp": now + settings.jwt_access_expiry_seconds,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _create_refresh_token() -> tuple[str, str]:
    """Create a refresh token and its hash.

    Returns:
        (raw_token, token_hash) — raw is sent to client, hash stored in DB.
    """
    raw_token = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, token_hash


def _hash_refresh_token(raw_token: str) -> str:
    """Hash a refresh token for DB lookup."""
    return hashlib.sha256(raw_token.encode()).hexdigest()


async def _check_user_enrolled(db: AsyncSession, user_id: str) -> bool:
    """Check if user has an enrolled speaker profile."""
    result = await db.execute(
        select(Speaker).where(
            Speaker.user_id == user_id,
            Speaker.is_enrolled == True,  # noqa: E712
        )
    )
    return result.scalar_one_or_none() is not None


# ===========================================
# Google Verification
# ===========================================

def _verify_google_id_token(id_token: str) -> dict:
    """Verify a Google ID token and return the payload.

    Raises:
        HTTPException: If verification fails.
    """
    try:
        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_requests

        payload = google_id_token.verify_oauth2_token(
            id_token,
            google_requests.Request(),
            settings.google_client_id,
        )

        # Validate issuer
        if payload.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
            raise ValueError("Invalid issuer")

        return payload
    except Exception as e:
        logger.warning("Google token verification failed", extra={"error": str(e)})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )


# ===========================================
# Endpoints
# ===========================================

@router.post("/google", response_model=TokenResponse)
async def google_auth(
    request: GoogleAuthRequest,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate with Google ID token.

    Verifies the Google ID token, finds or creates the user,
    and returns a JWT access token + refresh token pair.
    """
    # Verify Google ID token
    payload = _verify_google_id_token(request.id_token)

    google_id = payload["sub"]
    email = payload.get("email")
    name = payload.get("name", "")
    picture = payload.get("picture")

    # Find existing user by google_id
    result = await db.execute(
        select(User).where(User.google_id == google_id)
    )
    user = result.scalar_one_or_none()

    if user:
        # Update profile info on each login
        user.last_login_at = datetime.utcnow()
        if name:
            user.name = name
        if picture:
            user.profile_picture_url = picture
        if email:
            user.email = email
        logger.info("Google auth: existing user", extra={"user_id": user.id, "email": email})
    else:
        # Create new user
        user = User(
            google_id=google_id,
            email=email,
            name=name or "User",
            profile_picture_url=picture,
            is_verified=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        logger.info("Google auth: new user created", extra={"user_id": user.id, "email": email})

    # Generate tokens
    access_token = _create_access_token(user.id)
    raw_refresh, refresh_hash = _create_refresh_token()

    # Store refresh token in DB
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=datetime.utcnow() + timedelta(days=settings.jwt_refresh_expiry_days),
    )
    db.add(refresh_record)

    # Check enrollment status
    is_enrolled = await _check_user_enrolled(db, user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.jwt_access_expiry_seconds,
        user=UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            profile_picture_url=user.profile_picture_url,
            is_enrolled=is_enrolled,
        ),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Refresh an access token using a refresh token.

    Implements token rotation: the old refresh token is revoked
    and a new one is issued.
    """
    token_hash = _hash_refresh_token(request.refresh_token)

    # Look up refresh token
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    stored_token = result.scalar_one_or_none()

    if not stored_token:
        logger.warning("Refresh token not found")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if stored_token.revoked:
        logger.warning("Revoked refresh token used", extra={"user_id": stored_token.user_id})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if stored_token.expires_at < datetime.utcnow():
        logger.warning("Expired refresh token used", extra={"user_id": stored_token.user_id})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Revoke the old refresh token (rotation)
    stored_token.revoked = True

    # Get the user
    user_result = await db.execute(
        select(User).where(User.id == stored_token.user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Issue new tokens
    access_token = _create_access_token(user.id)
    raw_refresh, refresh_hash = _create_refresh_token()

    new_refresh = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=datetime.utcnow() + timedelta(days=settings.jwt_refresh_expiry_days),
    )
    db.add(new_refresh)

    is_enrolled = await _check_user_enrolled(db, user.id)

    logger.info("Token refresh", extra={"user_id": user.id})

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.jwt_access_expiry_seconds,
        user=UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            profile_picture_url=user.profile_picture_url,
            is_enrolled=is_enrolled,
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the current authenticated user's profile."""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    is_enrolled = await _check_user_enrolled(db, user.id)

    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        profile_picture_url=user.profile_picture_url,
        is_enrolled=is_enrolled,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Logout — revoke all refresh tokens for the current user."""
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked == False,  # noqa: E712
        )
        .values(revoked=True)
    )

    logger.info("User logout — all refresh tokens revoked", extra={"user_id": user_id})
