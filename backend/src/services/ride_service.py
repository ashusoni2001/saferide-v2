"""
Ride Service

Business logic for ride management.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.core.types import RideStatus, ThreatLevel
from src.core.exceptions import RideNotFoundError, RideStateError
from src.db.models import Ride, Alert, TranscriptLog, ThreatLog
from .base import BaseService

logger = get_logger(__name__)


class RideService(BaseService[Ride]):
    """Service for managing rides."""

    def __init__(self, db: AsyncSession):
        super().__init__(db, Ride)

    async def create_ride(
        self,
        user_id: str,
        vehicle_info: Optional[dict] = None,
        start_location: Optional[dict] = None,
    ) -> Ride:
        """
        Create a new ride.

        Args:
            user_id: User ID creating the ride
            vehicle_info: Optional vehicle details
            start_location: Optional starting location

        Returns:
            Created ride instance
        """
        ride = await self.create(
            user_id=user_id,
            status=RideStatus.PENDING,
            vehicle_info=vehicle_info,
            start_location=start_location,
        )

        logger.info(
            f"Ride created",
            extra={"ride_id": ride.id, "user_id": user_id},
        )

        return ride

    async def start_ride(self, ride_id: str) -> Ride:
        """
        Start a ride (change status from PENDING/ENROLLING to ACTIVE).

        Args:
            ride_id: Ride ID

        Returns:
            Updated ride instance

        Raises:
            RideNotFoundError: If ride doesn't exist
            RideStateError: If ride is not in valid state to start
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        if ride.status not in [RideStatus.PENDING, RideStatus.ENROLLING]:
            raise RideStateError(
                ride_id=ride_id,
                current_state=ride.status.value,
                attempted_action="start",
            )

        ride.status = RideStatus.ACTIVE
        ride.actual_start = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(ride)

        logger.info(
            f"Ride started",
            extra={"ride_id": ride_id, "status": ride.status.value},
        )

        return ride

    async def end_ride(self, ride_id: str) -> Ride:
        """
        End a ride normally.

        Args:
            ride_id: Ride ID

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        if ride.status not in [RideStatus.ACTIVE, RideStatus.PAUSED, RideStatus.ALERT]:
            raise RideStateError(
                ride_id=ride_id,
                current_state=ride.status.value,
                attempted_action="end",
            )

        ride.status = RideStatus.COMPLETED
        ride.actual_end = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(ride)

        logger.info(
            f"Ride ended",
            extra={
                "ride_id": ride_id,
                "duration_seconds": ride.duration_seconds,
                "threat_count": ride.threat_count,
            },
        )

        return ride

    async def cancel_ride(self, ride_id: str) -> Ride:
        """
        Cancel a ride.

        Args:
            ride_id: Ride ID

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        if ride.status in [RideStatus.COMPLETED, RideStatus.CANCELLED]:
            raise RideStateError(
                ride_id=ride_id,
                current_state=ride.status.value,
                attempted_action="cancel",
            )

        ride.status = RideStatus.CANCELLED
        ride.actual_end = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(ride)

        logger.info(f"Ride cancelled", extra={"ride_id": ride_id})

        return ride

    async def update_threat_level(
        self,
        ride_id: str,
        threat_level: ThreatLevel,
    ) -> Ride:
        """
        Update the maximum threat level for a ride.

        Args:
            ride_id: Ride ID
            threat_level: New threat level

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        # Only update if new level is higher
        threat_order = [
            ThreatLevel.SAFE,
            ThreatLevel.LOW,
            ThreatLevel.MEDIUM,
            ThreatLevel.HIGH,
            ThreatLevel.CRITICAL,
        ]

        current_idx = threat_order.index(ride.max_threat_level)
        new_idx = threat_order.index(threat_level)

        if new_idx > current_idx:
            ride.max_threat_level = threat_level
            ride.threat_count += 1

            await self.db.flush()
            await self.db.refresh(ride)

            logger.warning(
                f"Threat level increased",
                extra={
                    "ride_id": ride_id,
                    "threat_level": threat_level.value,
                    "threat_count": ride.threat_count,
                },
            )

        return ride

    async def trigger_alert(self, ride_id: str) -> Ride:
        """
        Trigger alert state for a ride.

        Args:
            ride_id: Ride ID

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        ride.status = RideStatus.ALERT
        ride.alert_triggered = True

        await self.db.flush()
        await self.db.refresh(ride)

        logger.warning(
            f"Alert triggered for ride",
            extra={"ride_id": ride_id},
        )

        return ride

    async def get_user_rides(
        self,
        user_id: str,
        status: Optional[RideStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Ride]:
        """
        Get rides for a user.

        Args:
            user_id: User ID
            status: Optional filter by status
            skip: Pagination offset
            limit: Pagination limit

        Returns:
            List of rides
        """
        query = select(Ride).where(Ride.user_id == user_id)

        if status:
            query = query.where(Ride.status == status)

        query = query.order_by(Ride.created_at.desc()).offset(skip).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def count_user_rides(
        self,
        user_id: str,
        status: Optional[RideStatus] = None,
    ) -> int:
        """
        Count total rides for a user (for pagination).

        Args:
            user_id: User ID
            status: Optional filter by status

        Returns:
            Total count of matching rides
        """
        query = select(func.count()).select_from(Ride).where(Ride.user_id == user_id)

        if status:
            query = query.where(Ride.status == status)

        result = await self.db.execute(query)
        return result.scalar_one()

    async def get_active_ride(self, user_id: str) -> Optional[Ride]:
        """
        Get the active ride for a user (if any).

        Args:
            user_id: User ID

        Returns:
            Active ride or None
        """
        result = await self.db.execute(
            select(Ride).where(
                and_(
                    Ride.user_id == user_id,
                    Ride.status.in_([
                        RideStatus.PENDING,
                        RideStatus.ENROLLING,
                        RideStatus.ACTIVE,
                        RideStatus.ALERT,
                    ]),
                )
            )
        )
        return result.scalar_one_or_none()

    async def set_speaker_profiles(
        self,
        ride_id: str,
        passenger_speaker_id: Optional[str] = None,
        driver_speaker_id: Optional[str] = None,
    ) -> Ride:
        """
        Set speaker profiles for a ride.

        Args:
            ride_id: Ride ID
            passenger_speaker_id: Passenger speaker profile ID
            driver_speaker_id: Driver speaker profile ID

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        if passenger_speaker_id:
            ride.passenger_speaker_id = passenger_speaker_id
        if driver_speaker_id:
            ride.driver_speaker_id = driver_speaker_id

        await self.db.flush()
        await self.db.refresh(ride)

        logger.info(
            f"Speaker profiles set for ride",
            extra={
                "ride_id": ride_id,
                "passenger_speaker_id": passenger_speaker_id,
                "driver_speaker_id": driver_speaker_id,
            },
        )

        return ride

    async def update_location(
        self,
        ride_id: str,
        location: dict,
    ) -> Ride:
        """
        Update current location for a ride.

        Args:
            ride_id: Ride ID
            location: Location dict with lat, lng, etc.

        Returns:
            Updated ride instance
        """
        ride = await self.get_by_id(ride_id)
        if not ride:
            raise RideNotFoundError(ride_id)

        ride.current_location = location

        await self.db.flush()

        return ride
