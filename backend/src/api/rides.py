"""
Rides API Router

REST endpoints for ride management.

Implements:
- P4-006: POST /api/v1/rides (create)
- P4-007: GET /api/v1/rides/{id} (read)
- P4-008: PUT /api/v1/rides/{id} (update)
- P4-009: DELETE /api/v1/rides/{id} (end)
- P4-010: GET /api/v1/rides (list)
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.core.types import RideStatus, SpeakerRole
from src.core.exceptions import RideNotFoundError, RideStateError
from src.services.ride_service import RideService
from src.services.speaker_service import SpeakerService
from .deps import get_db, get_current_user_id, get_ride_service, get_speaker_service
from .schemas import (
    RideCreateRequest,
    RideUpdateRequest,
    RideResponse,
    RideListResponse,
)

logger = get_logger(__name__)

router = APIRouter()


def _ride_to_response(ride) -> RideResponse:
    """Convert ride model to response schema."""
    return RideResponse(
        id=ride.id,
        user_id=ride.user_id,
        status=ride.status,
        passenger_speaker_id=ride.passenger_speaker_id,
        driver_speaker_id=ride.driver_speaker_id,
        start_location=ride.start_location,
        end_location=ride.end_location,
        current_location=ride.current_location,
        scheduled_start=ride.scheduled_start,
        actual_start=ride.actual_start,
        actual_end=ride.actual_end,
        max_threat_level=ride.max_threat_level,
        threat_count=ride.threat_count,
        alert_triggered=ride.alert_triggered,
        vehicle_info=ride.vehicle_info,
        created_at=ride.created_at,
        updated_at=ride.updated_at,
        duration_seconds=ride.duration_seconds,
    )


@router.post(
    "",
    response_model=RideResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new ride",
    description="Create a new ride session. The ride starts in PENDING status.",
)
async def create_ride(
    request: RideCreateRequest,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    Create a new ride.

    - Validates user doesn't have an active ride
    - Creates ride in PENDING status
    - Returns the created ride
    """
    # Check for existing active ride
    active_ride = await ride_service.get_active_ride(user_id)
    if active_ride:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User already has an active ride: {active_ride.id}",
        )

    # Create ride
    ride = await ride_service.create_ride(
        user_id=user_id,
        vehicle_info=request.vehicle_info.model_dump() if request.vehicle_info else None,
        start_location=request.start_location.model_dump() if request.start_location else None,
    )

    await ride_service.db.commit()

    logger.info(f"Ride created via API", extra={"ride_id": ride.id, "user_id": user_id})

    return _ride_to_response(ride)


@router.get(
    "/{ride_id}",
    response_model=RideResponse,
    summary="Get ride by ID",
    description="Get details of a specific ride.",
)
async def get_ride(
    ride_id: str,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    Get a ride by ID.

    - Validates user owns the ride
    - Returns ride details
    """
    ride = await ride_service.get_by_id(ride_id)

    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )

    # Verify ownership
    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this ride",
        )

    return _ride_to_response(ride)


@router.put(
    "/{ride_id}",
    response_model=RideResponse,
    summary="Update ride",
    description="Update ride details or status.",
)
async def update_ride(
    ride_id: str,
    request: RideUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    Update a ride.

    - Can update status, location, vehicle info
    - Validates status transitions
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
            detail="Not authorized to update this ride",
        )

    try:
        # Handle status transitions
        if request.status:
            if request.status == RideStatus.ACTIVE and ride.status in [
                RideStatus.PENDING,
                RideStatus.ENROLLING,
            ]:
                ride = await ride_service.start_ride(ride_id)
            elif request.status == RideStatus.COMPLETED:
                ride = await ride_service.end_ride(ride_id)
            elif request.status == RideStatus.CANCELLED:
                ride = await ride_service.cancel_ride(ride_id)
            else:
                # Direct status update for other transitions
                ride = await ride_service.update(ride_id, status=request.status)

        # Update location
        if request.current_location:
            ride = await ride_service.update_location(
                ride_id,
                request.current_location.model_dump(),
            )

        # Update vehicle info
        if request.vehicle_info:
            ride = await ride_service.update(
                ride_id,
                vehicle_info=request.vehicle_info.model_dump(),
            )

        # Update end location
        if request.end_location:
            ride = await ride_service.update(
                ride_id,
                end_location=request.end_location.model_dump(),
            )

        await ride_service.db.commit()

        # Refresh to get latest state
        ride = await ride_service.get_by_id(ride_id)

        logger.info(
            f"Ride updated via API",
            extra={"ride_id": ride_id, "status": ride.status.value},
        )

        return _ride_to_response(ride)

    except RideStateError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete(
    "/{ride_id}",
    response_model=RideResponse,
    summary="End ride",
    description="End a ride session. Sets status to COMPLETED if active, CANCELLED if pending.",
)
async def end_ride(
    ride_id: str,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    End a ride.

    - If ACTIVE, ends normally (COMPLETED)
    - If PENDING/ENROLLING, cancels (CANCELLED)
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
            detail="Not authorized to end this ride",
        )

    try:
        if ride.status in [RideStatus.ACTIVE, RideStatus.PAUSED, RideStatus.ALERT]:
            ride = await ride_service.end_ride(ride_id)
        elif ride.status in [RideStatus.PENDING, RideStatus.ENROLLING]:
            ride = await ride_service.cancel_ride(ride_id)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot end ride in status: {ride.status.value}",
            )

        await ride_service.db.commit()

        logger.info(
            f"Ride ended via API",
            extra={"ride_id": ride_id, "final_status": ride.status.value},
        )

        return _ride_to_response(ride)

    except RideStateError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get(
    "",
    response_model=RideListResponse,
    summary="List rides",
    description="Get a paginated list of user's rides.",
)
async def list_rides(
    status: Optional[RideStatus] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum records to return"),
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    List user's rides with optional filters.

    - Supports pagination
    - Can filter by status
    """
    rides = await ride_service.get_user_rides(
        user_id=user_id,
        status=status,
        skip=skip,
        limit=limit,
    )

    total = await ride_service.count_user_rides(user_id=user_id, status=status)

    return RideListResponse(
        rides=[_ride_to_response(r) for r in rides],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/{ride_id}/start",
    response_model=RideResponse,
    summary="Start ride",
    description="Start a pending ride. Changes status to ACTIVE.",
)
async def start_ride(
    ride_id: str,
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    Start a ride.

    - Ride must be in PENDING or ENROLLING status
    - Changes status to ACTIVE
    - Sets actual_start timestamp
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
            detail="Not authorized to start this ride",
        )

    try:
        ride = await ride_service.start_ride(ride_id)
        await ride_service.db.commit()

        logger.info(f"Ride started via API", extra={"ride_id": ride_id})

        return _ride_to_response(ride)

    except RideStateError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get(
    "/active/current",
    response_model=Optional[RideResponse],
    summary="Get active ride",
    description="Get the user's currently active ride, if any.",
)
async def get_active_ride(
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
):
    """
    Get user's active ride.

    Returns the current active ride or null if none.
    """
    ride = await ride_service.get_active_ride(user_id)

    if not ride:
        return None

    return _ride_to_response(ride)


@router.put(
    "/{ride_id}/speaker",
    response_model=RideResponse,
    summary="Associate speaker with ride",
    description="Link an enrolled speaker profile to a ride for RVFM matching.",
)
async def set_ride_speaker(
    ride_id: str,
    speaker_id: str = Query(..., description="Speaker profile ID"),
    role: SpeakerRole = Query(SpeakerRole.PASSENGER, description="Speaker role"),
    user_id: str = Depends(get_current_user_id),
    ride_service: RideService = Depends(get_ride_service),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Associate an enrolled speaker with a ride for RVFM matching.

    - Speaker must exist, be enrolled, and belong to the user
    - Ride must exist and belong to the user
    - Sets passenger_speaker_id or driver_speaker_id on the ride
    """
    # Validate ride
    ride = await ride_service.get_by_id(ride_id)
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride not found: {ride_id}",
        )
    if ride.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this ride",
        )

    # Validate speaker
    speaker = await speaker_service.get_by_id(speaker_id)
    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )
    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to use this speaker profile",
        )
    if not speaker.is_enrolled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Speaker is not enrolled (no voice embedding)",
        )

    # Associate speaker with ride
    if role == SpeakerRole.PASSENGER:
        ride = await ride_service.set_speaker_profiles(
            ride_id, passenger_speaker_id=speaker_id,
        )
    elif role == SpeakerRole.DRIVER:
        ride = await ride_service.set_speaker_profiles(
            ride_id, driver_speaker_id=speaker_id,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role must be 'passenger' or 'driver'",
        )

    await ride_service.db.commit()

    logger.info(
        f"Speaker associated with ride",
        extra={
            "ride_id": ride_id,
            "speaker_id": speaker_id,
            "role": role.value,
        },
    )

    return _ride_to_response(ride)
