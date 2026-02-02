"""
Alerts API Router

REST endpoints for alert management.

Implements:
- P4-014: POST /api/v1/rides/{id}/alert
- P4-015: PUT /api/v1/rides/{id}/alert/cancel
- P4-016: GET /api/v1/rides/{id}/alerts
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.core.types import RideStatus, ThreatLevel
from src.core.exceptions import RideNotFoundError
from src.db.models import Alert, Ride
from src.services.ride_service import RideService
from .deps import get_db, get_current_user_id, get_ride_service
from .schemas import (
    AlertTriggerRequest,
    AlertCancelRequest,
    AlertResponse,
    AlertListResponse,
)

logger = get_logger(__name__)

router = APIRouter()


def _alert_to_response(alert) -> AlertResponse:
    """Convert alert model to response schema."""
    return AlertResponse(
        id=alert.id,
        ride_id=alert.ride_id,
        threat_level=alert.threat_level,
        threat_score=alert.threat_score,
        trigger_reason=alert.trigger_reason,
        categories=alert.categories,
        keywords_detected=alert.keywords_detected,
        is_active=alert.is_active,
        is_cancelled=alert.is_cancelled,
        cancelled_by_user=alert.cancelled_by_user,
        escalated_to_emergency=alert.escalated_to_emergency,
        countdown_started_at=alert.countdown_started_at,
        countdown_seconds=alert.countdown_seconds,
        location=alert.location,
        triggered_at=alert.triggered_at,
        resolved_at=alert.resolved_at,
    )


@router.post(
    "/{ride_id}/alert",
    response_model=AlertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger alert",
    description="Manually trigger an alert for a ride. Starts countdown.",
)
async def trigger_alert(
    ride_id: str,
    request: AlertTriggerRequest,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Manually trigger an alert.

    - Creates an alert record
    - Sets ride status to ALERT
    - Starts countdown (default 30 seconds)
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to trigger alert for this ride",
        )

    if ride.status not in [RideStatus.ACTIVE, RideStatus.PAUSED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot trigger alert for ride in status: {ride.status.value}",
        )

    # Create alert record
    alert = Alert(
        ride_id=ride_id,
        threat_level=request.threat_level,
        threat_score=0.95 if request.threat_level == ThreatLevel.CRITICAL else 0.8,
        trigger_reason=request.reason,
        categories=["manual_trigger"],
        is_active=True,
        countdown_started_at=datetime.utcnow(),
        countdown_seconds=30,
        location=request.location.model_dump() if request.location else ride.current_location,
    )

    db.add(alert)

    # Update ride status
    await ride_service.trigger_alert(ride_id)
    await ride_service.update_threat_level(ride_id, request.threat_level)

    await db.commit()
    await db.refresh(alert)

    logger.warning(
        f"Alert triggered manually via API",
        extra={
            "ride_id": ride_id,
            "alert_id": alert.id,
            "threat_level": request.threat_level.value,
            "reason": request.reason,
        },
    )

    return _alert_to_response(alert)


@router.put(
    "/{ride_id}/alert/cancel",
    response_model=AlertResponse,
    summary="Cancel alert",
    description="Cancel an active alert. User must confirm they are safe.",
)
async def cancel_alert(
    ride_id: str,
    request: AlertCancelRequest,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Cancel an active alert.

    - Marks alert as cancelled
    - Returns ride to ACTIVE status
    - Records cancellation metadata
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel alert for this ride",
        )

    # Find active alert
    result = await db.execute(
        select(Alert).where(
            and_(
                Alert.ride_id == ride_id,
                Alert.is_active == True,
                Alert.is_cancelled == False,
            )
        ).order_by(Alert.triggered_at.desc())
    )
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active alert found for this ride",
        )

    # Cancel the alert
    alert.is_active = False
    alert.is_cancelled = True
    alert.cancelled_by_user = True
    alert.resolved_at = datetime.utcnow()

    # Store cancellation metadata
    if request.reason:
        if alert.categories:
            alert.categories.append(f"cancelled: {request.reason}")
        else:
            alert.categories = [f"cancelled: {request.reason}"]

    # Return ride to active status
    ride.status = RideStatus.ACTIVE

    await db.commit()
    await db.refresh(alert)

    logger.info(
        f"Alert cancelled by user via API",
        extra={
            "ride_id": ride_id,
            "alert_id": alert.id,
            "reason": request.reason,
        },
    )

    return _alert_to_response(alert)


@router.get(
    "/{ride_id}/alerts",
    response_model=AlertListResponse,
    summary="List ride alerts",
    description="Get all alerts for a ride.",
)
async def list_alerts(
    ride_id: str,
    active_only: bool = Query(False, description="Only return active alerts"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    db: AsyncSession = Depends(get_db),
):
    """
    List alerts for a ride.

    - Returns alert history
    - Can filter by active status
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view alerts for this ride",
        )

    # Build query
    query = select(Alert).where(Alert.ride_id == ride_id)

    if active_only:
        query = query.where(Alert.is_active == True)

    query = query.order_by(Alert.triggered_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    alerts = list(result.scalars().all())

    return AlertListResponse(
        alerts=[_alert_to_response(a) for a in alerts],
        total=len(alerts),  # TODO: Proper count query
    )


@router.get(
    "/{ride_id}/alert/active",
    response_model=Optional[AlertResponse],
    summary="Get active alert",
    description="Get the currently active alert for a ride, if any.",
)
async def get_active_alert(
    ride_id: str,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Get the active alert for a ride.

    Returns None if no active alert exists.
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view alerts for this ride",
        )

    result = await db.execute(
        select(Alert).where(
            and_(
                Alert.ride_id == ride_id,
                Alert.is_active == True,
            )
        ).order_by(Alert.triggered_at.desc())
    )
    alert = result.scalar_one_or_none()

    if not alert:
        return None

    return _alert_to_response(alert)


@router.post(
    "/{ride_id}/alert/escalate",
    response_model=AlertResponse,
    summary="Escalate to emergency",
    description="Escalate an active alert to emergency services.",
)
async def escalate_alert(
    ride_id: str,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Escalate alert to emergency services.

    - Marks alert as escalated
    - Sets ride status to EMERGENCY
    - Triggers emergency notifications (TODO: Phase 9)
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to escalate alert for this ride",
        )

    # Find active alert
    result = await db.execute(
        select(Alert).where(
            and_(
                Alert.ride_id == ride_id,
                Alert.is_active == True,
            )
        ).order_by(Alert.triggered_at.desc())
    )
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active alert to escalate",
        )

    # Escalate
    alert.escalated_to_emergency = True
    alert.threat_level = ThreatLevel.CRITICAL

    # Update ride status
    ride.status = RideStatus.EMERGENCY

    # TODO: Trigger emergency notifications (Phase 9)
    # - Notify emergency contacts
    # - Call emergency services API
    # - Send location data

    await db.commit()
    await db.refresh(alert)

    logger.warning(
        f"Alert escalated to emergency via API",
        extra={
            "ride_id": ride_id,
            "alert_id": alert.id,
            "location": ride.current_location,
        },
    )

    return _alert_to_response(alert)
