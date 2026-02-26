"""
Notification Backend Interface

Abstract base class for all notification backends (console, Twilio, FCM, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class NotificationResult:
    """Result of a notification attempt."""

    success: bool
    channel: str  # "sms", "push", "console"
    recipient: str
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class NotificationBackend(ABC):
    """Abstract interface for notification delivery backends."""

    @abstractmethod
    async def send_sms(self, phone: str, message: str) -> NotificationResult:
        """
        Send an SMS message.

        Args:
            phone: Recipient phone number (E.164 format)
            message: SMS body text

        Returns:
            NotificationResult with delivery status
        """
        ...

    @abstractmethod
    async def send_push(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> NotificationResult:
        """
        Send a push notification.

        Args:
            device_token: FCM/APNs device token
            title: Notification title
            body: Notification body
            data: Optional data payload

        Returns:
            NotificationResult with delivery status
        """
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if this backend is configured and available."""
        ...
