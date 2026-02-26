"""
WebSocket Authentication & Authorization Tests

Tests for ride_id ownership validation and WS connection rate limiting.
"""

import time
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock

from src.core.types import RideStatus


class TestValidateRideOwnership:
    """Tests for _validate_ride_ownership()."""

    async def test_valid_owner(self, db_session, test_user, test_ride):
        """Ride owner should pass validation."""
        from src.api.websocket import _validate_ride_ownership

        # Patch async_session_factory to use our test session
        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            result = await _validate_ride_ownership(test_ride.id, test_user.id)
            assert result is True

    async def test_wrong_user(self, db_session, test_user, test_user_2, test_ride):
        """Different user should fail validation."""
        from src.api.websocket import _validate_ride_ownership

        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            result = await _validate_ride_ownership(test_ride.id, test_user_2.id)
            assert result is False

    async def test_nonexistent_ride(self, db_session, test_user_2):
        """Non-existent ride_id should fail validation."""
        from src.api.websocket import _validate_ride_ownership

        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        # Use test_user_2 (not "test-user-id") to avoid dev bypass
        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            result = await _validate_ride_ownership("nonexistent-ride-id", test_user_2.id)
            assert result is False

    async def test_completed_ride_rejected(self, db_session, test_user_2):
        """Completed ride should not be connectable."""
        from src.api.websocket import _validate_ride_ownership
        from src.db.models import Ride

        ride = Ride(user_id=test_user_2.id, status=RideStatus.COMPLETED)
        db_session.add(ride)
        await db_session.flush()
        await db_session.refresh(ride)

        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            result = await _validate_ride_ownership(ride.id, test_user_2.id)
            assert result is False

    async def test_dev_bypass_test_user(self):
        """Dev mode: test-user-id should bypass validation."""
        from src.api.websocket import _validate_ride_ownership

        # Should return True without touching the DB
        result = await _validate_ride_ownership("any-ride-id", "test-user-id")
        assert result is True


class TestWSRateLimit:
    """Tests for ConnectionManager.check_rate_limit()."""

    def test_allows_under_limit(self):
        """Should allow connections under the limit."""
        from src.api.websocket import ConnectionManager

        mgr = ConnectionManager()
        assert mgr.check_rate_limit("user-1", max_per_minute=5) is True
        assert mgr.check_rate_limit("user-1", max_per_minute=5) is True

    def test_blocks_over_limit(self):
        """Should block when limit exceeded."""
        from src.api.websocket import ConnectionManager

        mgr = ConnectionManager()
        for _ in range(10):
            mgr.check_rate_limit("user-1", max_per_minute=10)

        # 11th should be blocked
        assert mgr.check_rate_limit("user-1", max_per_minute=10) is False

    def test_separate_users(self):
        """Rate limits are per-user."""
        from src.api.websocket import ConnectionManager

        mgr = ConnectionManager()
        for _ in range(10):
            mgr.check_rate_limit("user-1", max_per_minute=10)

        # user-2 should still be allowed
        assert mgr.check_rate_limit("user-2", max_per_minute=10) is True

    def test_expired_timestamps_pruned(self):
        """Old timestamps outside the window should be pruned."""
        from src.api.websocket import ConnectionManager

        mgr = ConnectionManager()
        # Manually inject old timestamps
        import time as _time
        now = _time.monotonic()
        mgr._connect_timestamps["user-1"] = [now - 120, now - 90, now - 61]

        # These are all >60s old, so user should be allowed
        assert mgr.check_rate_limit("user-1", max_per_minute=3) is True


class TestWSAuthentication:
    """Tests for _authenticate_websocket()."""

    async def test_empty_token_dev_bypass(self):
        """Empty token in dev mode returns test-user-id (dev bypass)."""
        from src.api.websocket import _authenticate_websocket

        # Empty string is falsy, so dev bypass kicks in
        result = await _authenticate_websocket("")
        assert result == "test-user-id"

    async def test_whitespace_token_rejected(self):
        """Whitespace-only token should return None (reject).

        Non-empty but whitespace-only token bypasses the `not token` check
        but fails the `not token.strip()` check in the JWT fallback.
        """
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket("   ")
        assert result is None

    async def test_none_token_dev_bypass(self):
        """None token in dev mode returns test-user-id."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket(None)
        assert result == "test-user-id"

    async def test_valid_raw_token_accepted(self):
        """Valid raw token should be accepted in dev mode."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket("my-user-id")
        assert result == "my-user-id"
