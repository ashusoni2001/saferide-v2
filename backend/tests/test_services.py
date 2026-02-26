"""
Service Layer Unit Tests

Tests for RideService and SpeakerService business logic.
"""

import pytest
from src.core.types import RideStatus, ThreatLevel, SpeakerRole
from src.core.exceptions import RideNotFoundError, RideStateError


# ===========================================
# RideService Tests
# ===========================================

class TestRideService:
    """Tests for RideService business logic."""

    async def test_create_ride(self, ride_service, test_user):
        ride = await ride_service.create_ride(user_id=test_user.id)
        assert ride.id is not None
        assert ride.user_id == test_user.id
        assert ride.status == RideStatus.PENDING

    async def test_create_ride_with_vehicle_info(self, ride_service, test_user):
        vehicle = {"license_plate": "MH01AB1234", "color": "white"}
        ride = await ride_service.create_ride(
            user_id=test_user.id, vehicle_info=vehicle
        )
        assert ride.vehicle_info == vehicle

    async def test_start_ride(self, ride_service, test_pending_ride):
        ride = await ride_service.start_ride(test_pending_ride.id)
        assert ride.status == RideStatus.ACTIVE
        assert ride.actual_start is not None

    async def test_start_ride_not_found(self, ride_service):
        with pytest.raises(RideNotFoundError):
            await ride_service.start_ride("nonexistent-id")

    async def test_start_ride_invalid_state(self, ride_service, test_ride):
        # test_ride is already ACTIVE
        with pytest.raises(RideStateError):
            await ride_service.start_ride(test_ride.id)

    async def test_end_ride(self, ride_service, test_ride):
        ride = await ride_service.end_ride(test_ride.id)
        assert ride.status == RideStatus.COMPLETED
        assert ride.actual_end is not None

    async def test_end_ride_invalid_state(self, ride_service, db_session, test_user):
        from src.db.models import Ride
        completed_ride = Ride(
            user_id=test_user.id, status=RideStatus.COMPLETED
        )
        db_session.add(completed_ride)
        await db_session.flush()

        with pytest.raises(RideStateError):
            await ride_service.end_ride(completed_ride.id)

    async def test_cancel_ride(self, ride_service, test_ride):
        ride = await ride_service.cancel_ride(test_ride.id)
        assert ride.status == RideStatus.CANCELLED

    async def test_cancel_completed_ride_fails(self, ride_service, db_session, test_user):
        from src.db.models import Ride
        completed_ride = Ride(
            user_id=test_user.id, status=RideStatus.COMPLETED
        )
        db_session.add(completed_ride)
        await db_session.flush()

        with pytest.raises(RideStateError):
            await ride_service.cancel_ride(completed_ride.id)

    async def test_update_threat_level(self, ride_service, test_ride):
        ride = await ride_service.update_threat_level(
            test_ride.id, ThreatLevel.HIGH
        )
        assert ride.max_threat_level == ThreatLevel.HIGH
        assert ride.threat_count == 1

    async def test_update_threat_level_only_increases(self, ride_service, test_ride):
        await ride_service.update_threat_level(test_ride.id, ThreatLevel.HIGH)
        ride = await ride_service.update_threat_level(
            test_ride.id, ThreatLevel.LOW
        )
        # Should not downgrade
        assert ride.max_threat_level == ThreatLevel.HIGH

    async def test_trigger_alert(self, ride_service, test_ride):
        ride = await ride_service.trigger_alert(test_ride.id)
        assert ride.status == RideStatus.ALERT
        assert ride.alert_triggered is True

    async def test_get_active_ride(self, ride_service, test_user, test_ride):
        ride = await ride_service.get_active_ride(test_user.id)
        assert ride is not None
        assert ride.id == test_ride.id

    async def test_get_active_ride_none(self, ride_service, test_user):
        ride = await ride_service.get_active_ride(test_user.id)
        assert ride is None

    async def test_get_user_rides(self, ride_service, test_user, test_ride):
        rides = await ride_service.get_user_rides(test_user.id)
        assert len(rides) == 1
        assert rides[0].id == test_ride.id


# ===========================================
# SpeakerService Tests
# ===========================================

class TestSpeakerService:
    """Tests for SpeakerService business logic."""

    async def test_create_speaker(self, speaker_service, test_user):
        speaker = await speaker_service.create_speaker(
            user_id=test_user.id,
            role=SpeakerRole.PASSENGER,
            name="Test Passenger",
        )
        assert speaker.id is not None
        assert speaker.user_id == test_user.id
        assert speaker.role == SpeakerRole.PASSENGER
        assert speaker.is_enrolled is False

    async def test_delete_speaker(self, speaker_service, test_user):
        speaker = await speaker_service.create_speaker(
            user_id=test_user.id,
            role=SpeakerRole.DRIVER,
            name="Test Driver",
        )
        result = await speaker_service.delete(speaker.id)
        assert result is True

    async def test_delete_nonexistent(self, speaker_service):
        result = await speaker_service.delete("nonexistent-id")
        assert result is False
