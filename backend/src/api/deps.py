"""
API Dependencies

Dependency injection for API routes.
"""

from typing import AsyncGenerator, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger, settings
from src.core.exceptions import AuthenticationError
from src.db.base import async_session_factory
from src.services.ride_service import RideService
from src.services.speaker_service import SpeakerService

logger = get_logger(__name__)

# Security scheme for JWT authentication
security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session dependency.

    Yields:
        AsyncSession: Database session
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    """
    Get current user ID from JWT token.

    For development, allows bypass with a test user.
    In production, validates JWT token.

    Args:
        credentials: HTTP Bearer token

    Returns:
        User ID string

    Raises:
        HTTPException: If authentication fails
    """
    # Development bypass — no credentials required
    if settings.is_development and not credentials:
        logger.warning("Development mode: using test user")
        return "test-user-id"

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        if settings.is_development:
            # Dev mode: try JWT first, fall back to raw token as user_id
            try:
                payload = jwt.decode(
                    token,
                    settings.jwt_secret,
                    algorithms=[settings.jwt_algorithm],
                )
                return payload["user_id"]
            except (jwt.InvalidTokenError, KeyError):
                # Dev mode: accept raw token as user_id, but reject empty
                if not token or not token.strip():
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Empty token provided",
                        headers={"WWW-Authenticate": "Bearer"},
                    )
                return token

        # Production: strict JWT validation
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        return payload["user_id"]

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        logger.error(f"JWT validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[str]:
    """
    Get current user ID if authenticated, None otherwise.

    Useful for endpoints that work with or without auth.
    """
    if not credentials:
        return None

    try:
        return await get_current_user_id(credentials)
    except HTTPException:
        return None


def get_ride_service(
    db: AsyncSession = Depends(get_db),
) -> RideService:
    """Get ride service dependency."""
    return RideService(db)


def get_speaker_service(
    db: AsyncSession = Depends(get_db),
) -> SpeakerService:
    """Get speaker service dependency."""
    return SpeakerService(db)


def get_notification_service():
    """Get the global notification service dependency."""
    from src.main import get_notification_service as _get_ns
    return _get_ns()
