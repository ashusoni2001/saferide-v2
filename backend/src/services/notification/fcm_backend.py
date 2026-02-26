"""
Firebase Cloud Messaging (FCM) Notification Backend

Sends push notifications via FCM. Gracefully degrades if not configured.
"""

from pathlib import Path
from typing import Optional

from src.core import get_logger, settings

from .base import NotificationBackend, NotificationResult

logger = get_logger(__name__)


class FCMBackend(NotificationBackend):
    """Firebase Cloud Messaging push notification backend."""

    def __init__(self):
        self._initialized = False

        if self._is_configured():
            try:
                import firebase_admin
                from firebase_admin import credentials

                cred_path = Path(settings.fcm_credentials_path)
                if cred_path.exists():
                    cred = credentials.Certificate(str(cred_path))
                    # Only initialize if no app exists
                    if not firebase_admin._apps:
                        firebase_admin.initialize_app(cred)
                    self._initialized = True
                    logger.info("FCM backend initialized")
                else:
                    logger.warning(
                        f"FCM credentials file not found: {cred_path}"
                    )
            except ImportError:
                logger.warning(
                    "firebase-admin package not installed. "
                    "Install with: pip install firebase-admin>=6.0.0"
                )
            except Exception as e:
                logger.error(f"FCM initialization failed: {e}")

    def _is_configured(self) -> bool:
        return bool(
            settings.fcm_credentials_path and settings.fcm_project_id
        )

    async def send_sms(self, phone: str, message: str) -> NotificationResult:
        # FCM doesn't do SMS
        return NotificationResult(
            success=False,
            channel="fcm_sms",
            recipient=phone,
            error="FCM backend does not support SMS",
        )

    async def send_push(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> NotificationResult:
        if not self._initialized:
            return NotificationResult(
                success=False,
                channel="fcm_push",
                recipient=device_token,
                error="FCM not configured or not available",
            )

        try:
            from firebase_admin import messaging
            import asyncio

            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data={k: str(v) for k, v in (data or {}).items()},
                token=device_token,
                android=messaging.AndroidConfig(
                    priority="high",
                    notification=messaging.AndroidNotification(
                        sound="default",
                        priority="high",
                        channel_id="saferide_alerts",
                    ),
                ),
            )

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: messaging.send(message),
            )

            logger.info(
                "FCM push sent",
                extra={
                    "message_id": response,
                    "token": device_token[:20] + "...",
                },
            )

            return NotificationResult(
                success=True,
                channel="fcm_push",
                recipient=device_token,
            )

        except Exception as e:
            logger.error(
                f"FCM push failed: {e}",
                extra={"token": device_token[:20] + "..."},
            )
            return NotificationResult(
                success=False,
                channel="fcm_push",
                recipient=device_token,
                error=str(e),
            )

    async def is_available(self) -> bool:
        return self._initialized
