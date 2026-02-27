"""
WebSocket Authentication & Authorization Tests

Adversarial tests for WS auth (JWT-only, no dev bypass)
and ride ownership validation.
"""

import base64
import json
import time

import jwt as pyjwt
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock

from src.core import settings
from src.core.types import RideStatus
from tests.conftest import make_test_jwt


# ===========================================
# WS Authentication — Adversarial
# ===========================================


class TestWSAuthentication:
    """Adversarial tests for _authenticate_websocket()."""

    async def test_valid_jwt_authenticates(self):
        """Valid JWT → returns user_id."""
        from src.api.websocket import _authenticate_websocket

        token = make_test_jwt("ws-user-1")
        result = await _authenticate_websocket(token)
        assert result == "ws-user-1"

    async def test_expired_jwt_returns_none(self):
        """Expired JWT → None (connection rejected)."""
        from src.api.websocket import _authenticate_websocket

        token = make_test_jwt("u1", expired=True)
        result = await _authenticate_websocket(token)
        assert result is None

    async def test_none_token_returns_none(self):
        """None token → None (NOT 'test-user-id')."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket(None)
        assert result is None

    async def test_empty_token_returns_none(self):
        """Empty string → None (NOT 'test-user-id')."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket("")
        assert result is None

    async def test_raw_token_returns_none(self):
        """Raw 'my-user-id' string → None (NOT accepted)."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket("my-user-id")
        assert result is None

    async def test_none_alg_attack_ws(self):
        """JWT with alg:none → None."""
        from src.api.websocket import _authenticate_websocket

        header = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=")
        payload = base64.urlsafe_b64encode(json.dumps({"user_id": "attacker", "exp": time.time() + 3600}).encode()).rstrip(b"=")
        token = f"{header.decode()}.{payload.decode()}."

        result = await _authenticate_websocket(token)
        assert result is None

    async def test_wrong_secret_ws(self):
        """JWT signed with wrong key → None."""
        from src.api.websocket import _authenticate_websocket

        token = pyjwt.encode(
            {"user_id": "u1", "exp": time.time() + 3600},
            "wrong-secret",
            algorithm="HS256",
        )
        result = await _authenticate_websocket(token)
        assert result is None

    async def test_malformed_jwt_ws(self):
        """'aaa.bbb.ccc' garbage → None (no crash)."""
        from src.api.websocket import _authenticate_websocket

        result = await _authenticate_websocket("aaa.bbb.ccc")
        assert result is None


# ===========================================
# Ride Ownership — No Bypass
# ===========================================


class TestRideOwnershipNoBypass:
    """Verify ride ownership has no dev bypass."""

    async def test_no_test_user_bypass(self, db_session):
        """user_id='test-user-id' with arbitrary ride → False (no bypass)."""
        from src.api.websocket import _validate_ride_ownership

        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            result = await _validate_ride_ownership("any-ride-id", "test-user-id")
            assert result is False  # Must check DB, no bypass

    async def test_ownership_requires_db_match(self, db_session, test_user, test_user_2, test_ride):
        """Valid user + wrong ride → False."""
        from src.api.websocket import _validate_ride_ownership

        mock_session_factory = MagicMock()
        mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=db_session)
        mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.api.websocket.async_session_factory", mock_session_factory):
            # test_ride belongs to test_user, not test_user_2
            result = await _validate_ride_ownership(test_ride.id, test_user_2.id)
            assert result is False


# ===========================================
# Existing Ride Ownership Tests (kept)
# ===========================================


class TestValidateRideOwnership:
    """Tests for _validate_ride_ownership()."""

    async def test_valid_owner(self, db_session, test_user, test_ride):
        """Ride owner should pass validation."""
        from src.api.websocket import _validate_ride_ownership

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


# ===========================================
# Rate Limiting Tests (kept unchanged)
# ===========================================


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
        import time as _time
        now = _time.monotonic()
        mgr._connect_timestamps["user-1"] = [now - 120, now - 90, now - 61]

        # These are all >60s old, so user should be allowed
        assert mgr.check_rate_limit("user-1", max_per_minute=3) is True
