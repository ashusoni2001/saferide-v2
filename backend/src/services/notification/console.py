"""
Console Notification Backend

Logs all notifications to structured logger. Used for development and testing.
Zero external dependencies.
"""

from typing import Optional

from src.core import get_logger

from .base import NotificationBackend, NotificationResult

logger = get_logger(__name__)


class ConsoleNotificationBackend(NotificationBackend):
    """Development backend that logs notifications to console."""

    async def send_sms(self, phone: str, message: str) -> NotificationResult:
        logger.info(
            "[NOTIFICATION:SMS] Message sent",
            extra={
                "channel": "sms",
                "recipient": phone,
                "message": message,
                "backend": "console",
            },
        )
        return NotificationResult(
            success=True,
            channel="console_sms",
            recipient=phone,
        )

    async def send_push(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> NotificationResult:
        logger.info(
            "[NOTIFICATION:PUSH] Push sent",
            extra={
                "channel": "push",
                "recipient": device_token[:20] + "...",
                "title": title,
                "body": body,
                "data": data,
                "backend": "console",
            },
        )
        return NotificationResult(
            success=True,
            channel="console_push",
            recipient=device_token,
        )

    async def is_available(self) -> bool:
        return True
