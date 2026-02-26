"""
Twilio SMS Notification Backend

Sends SMS via Twilio API. Gracefully degrades if not configured.
"""

from typing import Optional

from src.core import get_logger, settings

from .base import NotificationBackend, NotificationResult

logger = get_logger(__name__)


class TwilioSMSBackend(NotificationBackend):
    """Twilio SMS delivery backend."""

    def __init__(self):
        self._client = None
        self._from_number = settings.twilio_phone_number

        if self._is_configured():
            try:
                from twilio.rest import Client

                self._client = Client(
                    settings.twilio_account_sid,
                    settings.twilio_auth_token,
                )
                logger.info("Twilio SMS backend initialized")
            except ImportError:
                logger.warning(
                    "Twilio package not installed. "
                    "Install with: pip install twilio>=9.0.0"
                )
            except Exception as e:
                logger.error(f"Twilio initialization failed: {e}")

    def _is_configured(self) -> bool:
        return bool(
            settings.twilio_account_sid
            and settings.twilio_auth_token
            and settings.twilio_phone_number
        )

    async def send_sms(self, phone: str, message: str) -> NotificationResult:
        if not self._client:
            return NotificationResult(
                success=False,
                channel="twilio_sms",
                recipient=phone,
                error="Twilio not configured or not available",
            )

        try:
            # Twilio client is synchronous — run in executor for async compat
            import asyncio

            loop = asyncio.get_event_loop()
            msg = await loop.run_in_executor(
                None,
                lambda: self._client.messages.create(
                    to=phone,
                    from_=self._from_number,
                    body=message,
                ),
            )

            logger.info(
                "Twilio SMS sent",
                extra={
                    "sid": msg.sid,
                    "to": phone,
                    "status": msg.status,
                },
            )

            return NotificationResult(
                success=True,
                channel="twilio_sms",
                recipient=phone,
            )

        except Exception as e:
            logger.error(
                f"Twilio SMS failed: {e}",
                extra={"phone": phone},
            )
            return NotificationResult(
                success=False,
                channel="twilio_sms",
                recipient=phone,
                error=str(e),
            )

    async def send_push(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> NotificationResult:
        # Twilio doesn't do push — return not available
        return NotificationResult(
            success=False,
            channel="twilio_push",
            recipient=device_token,
            error="Twilio backend does not support push notifications",
        )

    async def is_available(self) -> bool:
        return self._client is not None
