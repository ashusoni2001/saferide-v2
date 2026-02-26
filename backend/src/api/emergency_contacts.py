"""
Emergency Contacts API Router

CRUD endpoints for managing user emergency contacts.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.db.models import User
from .deps import get_db, get_current_user_id
from .schemas import (
    EmergencyContact,
    EmergencyContactsRequest,
    EmergencyContactsResponse,
)

logger = get_logger(__name__)

router = APIRouter()


async def _get_or_create_user(
    db: AsyncSession, user_id: str
) -> User:
    """Get user by ID, or create a stub in dev mode."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        # In dev mode, auto-create user stub for convenience
        user = User(
            id=user_id,
            email=f"{user_id}@dev.local",
            name=user_id,
            password_hash="dev-stub",
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        logger.info(
            "Auto-created dev user stub",
            extra={"user_id": user_id},
        )

    return user


@router.get(
    "/me/emergency-contacts",
    response_model=EmergencyContactsResponse,
    summary="Get emergency contacts",
    description="Get the current user's emergency contacts.",
)
async def get_emergency_contacts(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get emergency contacts for the current user."""
    user = await _get_or_create_user(db, user_id)

    contacts_raw = user.emergency_contacts or []
    contacts = [EmergencyContact(**c) for c in contacts_raw]

    return EmergencyContactsResponse(
        contacts=contacts,
        updated_at=user.updated_at or user.created_at,
    )


@router.put(
    "/me/emergency-contacts",
    response_model=EmergencyContactsResponse,
    summary="Set emergency contacts",
    description="Set/replace all emergency contacts for the current user. Max 5 contacts.",
)
async def set_emergency_contacts(
    request: EmergencyContactsRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Set emergency contacts (replaces all existing)."""
    user = await _get_or_create_user(db, user_id)

    user.emergency_contacts = [c.model_dump() for c in request.contacts]
    user.updated_at = datetime.utcnow()

    await db.flush()
    await db.refresh(user)

    logger.info(
        "Emergency contacts updated",
        extra={
            "user_id": user_id,
            "count": len(request.contacts),
        },
    )

    return EmergencyContactsResponse(
        contacts=request.contacts,
        updated_at=user.updated_at,
    )


@router.delete(
    "/me/emergency-contacts",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear emergency contacts",
    description="Remove all emergency contacts for the current user.",
)
async def clear_emergency_contacts(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Clear all emergency contacts."""
    user = await _get_or_create_user(db, user_id)

    user.emergency_contacts = []
    user.updated_at = datetime.utcnow()

    await db.flush()

    logger.info(
        "Emergency contacts cleared",
        extra={"user_id": user_id},
    )
