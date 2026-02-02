"""
API Dependencies

Dependency injection for API routes.
"""

from typing import AsyncGenerator, Optional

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
    # Development bypass
    if settings.is_development and not credentials:
        logger.warning("Development mode: using test user")
        return "test-user-id"

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        # TODO: Implement proper JWT validation
        # For now, accept any token in development
        if settings.is_development:
            # In development, token is the user ID
            return credentials.credentials

        # Production: validate JWT
        # import jwt
        # payload = jwt.decode(
        #     credentials.credentials,
        #     settings.jwt_secret,
        #     algorithms=["HS256"],
        # )
        # return payload["user_id"]

        raise AuthenticationError("JWT validation not implemented")

    except Exception as e:
        logger.error(f"Authentication failed: {e}")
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
