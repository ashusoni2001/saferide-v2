"""
Notification Service

Orchestrates multi-channel notification delivery for alerts.
Fetches emergency contacts, dispatches via configured backend(s),
and updates alert tracking fields.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.db.models import Alert, Ride, User

from .base import NotificationBackend, NotificationResult

logger = get_logger(__name__)


class NotificationService:
    """Orchestrates alert notifications across channels."""

    def __init__(self, backends: list[NotificationBackend]):
        self._backends = backends

    @property
    def available_backends(self) -> list[NotificationBackend]:
        return self._backends

    async def notify_emergency_contacts(
        self,
        db: AsyncSession,
        alert_id: str,
        ride_id: str,
        user_id: str,
    ) -> list[NotificationResult]:
        """
        Send notifications to all emergency contacts for a user.

        Fetches contacts from User.emergency_contacts, sends SMS to each,
        and updates Alert.notifications_sent tracking.
        """
        # Fetch user's emergency contacts
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            logger.warning(
                "Cannot notify: user not found",
                extra={"user_id": user_id, "alert_id": alert_id},
            )
            return []

        contacts = user.emergency_contacts or []
        if not contacts:
            logger.info(
                "No emergency contacts configured",
                extra={"user_id": user_id, "alert_id": alert_id},
            )
            return []

        # Fetch ride for location context
        ride_result = await db.execute(select(Ride).where(Ride.id == ride_id))
        ride = ride_result.scalar_one_or_none()
        location = ride.current_location if ride else None

        # Build alert message
        message = self._build_alert_message(user.name, location)

        # Send to each contact via all available backends
        results: list[NotificationResult] = []
        for contact in contacts:
            phone = contact.get("phone")
            contact_name = contact.get("name", "Unknown")

            if not phone:
                continue

            for backend in self._backends:
                if not await backend.is_available():
                    continue

                try:
                    sms_result = await backend.send_sms(phone, message)
                    results.append(sms_result)
                    logger.info(
                        f"Alert notification sent to {contact_name}",
                        extra={
                            "alert_id": alert_id,
                            "contact_name": contact_name,
                            "phone": phone,
                            "channel": sms_result.channel,
                            "success": sms_result.success,
                        },
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to notify {contact_name}: {e}",
                        extra={"alert_id": alert_id, "phone": phone},
                    )
                    results.append(
                        NotificationResult(
                            success=False,
                            channel="sms",
                            recipient=phone,
                            error=str(e),
                        )
                    )

        # Update alert tracking
        await self._update_alert_tracking(db, alert_id, results)

        return results

    async def notify_escalation(
        self,
        db: AsyncSession,
        alert_id: str,
        ride_id: str,
        user_id: str,
    ) -> list[NotificationResult]:
        """
        Send escalation notifications (emergency level).

        Same as notify_emergency_contacts but with escalated message.
        """
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return []

        contacts = user.emergency_contacts or []
        if not contacts:
            return []

        ride_result = await db.execute(select(Ride).where(Ride.id == ride_id))
        ride = ride_result.scalar_one_or_none()
        location = ride.current_location if ride else None

        message = self._build_escalation_message(user.name, location)

        results: list[NotificationResult] = []
        for contact in contacts:
            phone = contact.get("phone")
            if not phone:
                continue

            for backend in self._backends:
                if not await backend.is_available():
                    continue

                try:
                    sms_result = await backend.send_sms(phone, message)
                    results.append(sms_result)
                except Exception as e:
                    logger.error(
                        f"Escalation notification failed: {e}",
                        extra={"alert_id": alert_id, "phone": phone},
                    )
                    results.append(
                        NotificationResult(
                            success=False,
                            channel="sms",
                            recipient=phone,
                            error=str(e),
                        )
                    )

        # Update alert tracking with escalation flag
        await self._update_alert_tracking(
            db, alert_id, results, emergency_services=True
        )

        return results

    async def _update_alert_tracking(
        self,
        db: AsyncSession,
        alert_id: str,
        results: list[NotificationResult],
        emergency_services: bool = False,
    ) -> None:
        """Update Alert.notifications_sent and boolean tracking fields."""
        alert_result = await db.execute(
            select(Alert).where(Alert.id == alert_id)
        )
        alert = alert_result.scalar_one_or_none()
        if not alert:
            return

        # Build notifications_sent JSON
        sent_record = alert.notifications_sent or {}
        sms_records = sent_record.get("sms", [])

        for r in results:
            sms_records.append(
                {
                    "phone": r.recipient,
                    "channel": r.channel,
                    "status": "sent" if r.success else "failed",
                    "error": r.error,
                    "at": r.timestamp,
                }
            )

        sent_record["sms"] = sms_records
        alert.notifications_sent = sent_record

        # Update boolean flags
        any_success = any(r.success for r in results)
        if any_success:
            alert.emergency_contacts_notified = True
        if emergency_services:
            alert.emergency_services_called = True

        await db.flush()

    def _build_alert_message(
        self, user_name: str, location: Optional[dict]
    ) -> str:
        """Build SMS message for initial alert."""
        msg = (
            f"SafeRide ALERT: {user_name} may be in danger during a ride. "
            f"They have not confirmed safety within the countdown period."
        )
        if location:
            lat = location.get("latitude") or location.get("lat")
            lng = location.get("longitude") or location.get("lng")
            if lat and lng:
                msg += f" Last known location: https://maps.google.com/?q={lat},{lng}"
        return msg

    def _build_escalation_message(
        self, user_name: str, location: Optional[dict]
    ) -> str:
        """Build SMS message for escalated emergency."""
        msg = (
            f"SafeRide EMERGENCY: {user_name} triggered an emergency alert! "
            f"Immediate assistance may be needed."
        )
        if location:
            lat = location.get("latitude") or location.get("lat")
            lng = location.get("longitude") or location.get("lng")
            if lat and lng:
                msg += f" Location: https://maps.google.com/?q={lat},{lng}"
        return msg
