"""
Notification Service Package

Pluggable notification system with multiple backend support.
"""

from .base import NotificationBackend, NotificationResult
from .console import ConsoleNotificationBackend
from .service import NotificationService
from .twilio_backend import TwilioSMSBackend
from .fcm_backend import FCMBackend

__all__ = [
    "NotificationBackend",
    "NotificationResult",
    "ConsoleNotificationBackend",
    "TwilioSMSBackend",
    "FCMBackend",
    "NotificationService",
]
