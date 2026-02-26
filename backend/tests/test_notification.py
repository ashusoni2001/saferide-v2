"""
Notification Service Tests

Tests for notification backends and the NotificationService orchestrator.
"""

import pytest
from src.services.notification import (
    ConsoleNotificationBackend,
    TwilioSMSBackend,
    NotificationService,
    NotificationResult,
)


class TestConsoleBackend:
    """Tests for ConsoleNotificationBackend."""

    async def test_send_sms(self):
        backend = ConsoleNotificationBackend()
        result = await backend.send_sms("+919876543210", "Test alert message")
        assert result.success is True
        assert result.channel == "console_sms"
        assert result.recipient == "+919876543210"
        assert result.error is None

    async def test_send_push(self):
        backend = ConsoleNotificationBackend()
        result = await backend.send_push(
            "device-token-abc123",
            title="SafeRide Alert",
            body="Threat detected",
            data={"ride_id": "123"},
        )
        assert result.success is True
        assert result.channel == "console_push"
        assert result.recipient == "device-token-abc123"

    async def test_is_available(self):
        backend = ConsoleNotificationBackend()
        assert await backend.is_available() is True


class TestTwilioBackendUnconfigured:
    """Tests for TwilioSMSBackend when not configured."""

    async def test_send_sms_not_configured(self):
        backend = TwilioSMSBackend()
        result = await backend.send_sms("+919876543210", "Test")
        assert result.success is False
        assert "not configured" in result.error.lower()

    async def test_is_available_not_configured(self):
        backend = TwilioSMSBackend()
        assert await backend.is_available() is False

    async def test_send_push_not_supported(self):
        backend = TwilioSMSBackend()
        result = await backend.send_push("token", "Title", "Body")
        assert result.success is False
        assert "not support" in result.error.lower()


class TestNotificationService:
    """Tests for NotificationService orchestrator."""

    async def test_notify_no_contacts(self, db_session, test_user):
        """User with no emergency contacts gets empty results."""
        # Clear contacts
        test_user.emergency_contacts = []
        await db_session.flush()

        service = NotificationService([ConsoleNotificationBackend()])
        results = await service.notify_emergency_contacts(
            db=db_session,
            alert_id="test-alert-id",
            ride_id="test-ride-id",
            user_id=test_user.id,
        )
        assert results == []

    async def test_notify_with_contacts(self, db_session, test_user, test_ride, test_alert):
        """User with contacts gets notification results."""
        service = NotificationService([ConsoleNotificationBackend()])
        results = await service.notify_emergency_contacts(
            db=db_session,
            alert_id=test_alert.id,
            ride_id=test_ride.id,
            user_id=test_user.id,
        )
        assert len(results) == 1
        assert results[0].success is True
        assert results[0].channel == "console_sms"

    async def test_notify_updates_alert_tracking(
        self, db_session, test_user, test_ride, test_alert
    ):
        """Notification service updates Alert.notifications_sent."""
        service = NotificationService([ConsoleNotificationBackend()])
        await service.notify_emergency_contacts(
            db=db_session,
            alert_id=test_alert.id,
            ride_id=test_ride.id,
            user_id=test_user.id,
        )

        await db_session.refresh(test_alert)
        assert test_alert.emergency_contacts_notified is True
        assert test_alert.notifications_sent is not None
        assert "sms" in test_alert.notifications_sent

    async def test_notify_nonexistent_user(self, db_session):
        """Nonexistent user returns empty results."""
        service = NotificationService([ConsoleNotificationBackend()])
        results = await service.notify_emergency_contacts(
            db=db_session,
            alert_id="x",
            ride_id="x",
            user_id="nonexistent",
        )
        assert results == []

    async def test_escalation_message(self, db_session, test_user, test_ride, test_alert):
        """Escalation sends notifications and sets emergency flag."""
        service = NotificationService([ConsoleNotificationBackend()])
        results = await service.notify_escalation(
            db=db_session,
            alert_id=test_alert.id,
            ride_id=test_ride.id,
            user_id=test_user.id,
        )
        assert len(results) == 1

        await db_session.refresh(test_alert)
        assert test_alert.emergency_services_called is True
