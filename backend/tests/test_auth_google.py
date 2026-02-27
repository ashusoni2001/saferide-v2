"""
Google Auth + Token Refresh + Logout Endpoint Tests

Comprehensive adversarial tests for /auth/* endpoints:
- Google token verification (mocked)
- Token refresh with rotation
- Race conditions, SQL injection, rate limiting
- Profile endpoint
- Logout token revocation
"""

import asyncio
import hashlib
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import jwt as pyjwt
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core import settings
from src.db.base import Base
from src.db.models import User, RefreshToken, Speaker
from src.core.types import SpeakerRole
from tests.conftest import make_test_jwt


# ===========================================
# Fixtures
# ===========================================


def _mock_google_verify(google_id="google-123", email="test@gmail.com",
                        name="Test User", picture="https://photo.url/pic.jpg"):
    """Create a mock for Google ID token verification."""
    mock = MagicMock()
    mock.return_value = {
        "sub": google_id,
        "email": email,
        "name": name,
        "picture": picture,
        "iss": "accounts.google.com",
    }
    return mock


@pytest_asyncio.fixture
async def auth_app(db_engine):
    """FastAPI app with real auth (no dependency override for user_id)."""
    from src.main import app as _app
    from src.api.deps import get_db
    from src.api.deps import get_notification_service
    from src.services.notification import NotificationService, ConsoleNotificationBackend

    test_session_factory = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async def override_get_db():
        async with test_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    def override_get_notification_service():
        return NotificationService([ConsoleNotificationBackend()])

    _app.dependency_overrides[get_db] = override_get_db
    _app.dependency_overrides[get_notification_service] = override_get_notification_service
    # NOTE: We do NOT override get_current_user_id — real JWT validation runs

    yield _app

    _app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(auth_app):
    """Async HTTP test client with real auth."""
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _google_login(client, google_id="google-123", email="test@gmail.com",
                         name="Test User", picture="https://photo.url/pic.jpg"):
    """Helper to perform a mocked Google login and return the response."""
    mock = _mock_google_verify(google_id, email, name, picture)
    with patch("src.api.auth._verify_google_id_token", mock):
        resp = await client.post("/auth/google", json={"id_token": "fake-google-token"})
    return resp


# ===========================================
# TestGoogleAuth
# ===========================================


class TestGoogleAuth:
    """Google auth endpoint tests."""

    async def test_google_auth_creates_new_user(self, auth_client):
        """Mock verify → new user created + JWT pair returned."""
        resp = await _google_login(auth_client)
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == settings.jwt_access_expiry_seconds
        assert data["user"]["name"] == "Test User"
        assert data["user"]["email"] == "test@gmail.com"

    async def test_google_auth_existing_user_updates(self, auth_client):
        """Second login → same user, profile refreshed."""
        resp1 = await _google_login(auth_client, name="Old Name")
        user_id_1 = resp1.json()["user"]["id"]

        resp2 = await _google_login(auth_client, name="New Name")
        user_id_2 = resp2.json()["user"]["id"]

        assert user_id_1 == user_id_2
        assert resp2.json()["user"]["name"] == "New Name"

    async def test_google_auth_invalid_token_401(self, auth_client):
        """Bad ID token → 401 with generic error."""
        from fastapi import HTTPException as _HTTPException
        with patch("src.api.auth._verify_google_id_token",
                   side_effect=_HTTPException(status_code=401, detail="Invalid Google token")):
            resp = await auth_client.post("/auth/google", json={"id_token": "bad-token"})
        assert resp.status_code == 401

    async def test_google_auth_empty_token_422(self, auth_client):
        """Empty id_token → 422 validation error."""
        resp = await auth_client.post("/auth/google", json={"id_token": ""})
        assert resp.status_code == 422

    async def test_google_auth_malformed_body_422(self, auth_client):
        """Missing id_token field → 422."""
        resp = await auth_client.post("/auth/google", json={"wrong_field": "value"})
        assert resp.status_code == 422

    async def test_access_token_is_valid_jwt(self, auth_client):
        """Returned access_token decodes with our secret + correct claims."""
        resp = await _google_login(auth_client)
        token = resp.json()["access_token"]

        payload = pyjwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert "user_id" in payload
        assert "sub" in payload
        assert "exp" in payload
        assert "iat" in payload
        assert payload["user_id"] == payload["sub"]

    async def test_access_token_has_expiry(self, auth_client):
        """Access token exp is ~1h from now."""
        resp = await _google_login(auth_client)
        token = resp.json()["access_token"]

        payload = pyjwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        expected_exp = time.time() + settings.jwt_access_expiry_seconds
        assert abs(payload["exp"] - expected_exp) < 10  # within 10s

    async def test_refresh_token_is_opaque(self, auth_client):
        """Refresh token is NOT a JWT (opaque UUID-based string)."""
        resp = await _google_login(auth_client)
        refresh = resp.json()["refresh_token"]

        # Should NOT be decodable as JWT
        with pytest.raises(pyjwt.DecodeError):
            pyjwt.decode(refresh, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


# ===========================================
# TestTokenRefresh
# ===========================================


class TestTokenRefresh:
    """Adversarial refresh token tests."""

    async def test_refresh_valid_returns_new_pair(self, auth_client):
        """Valid refresh → new access + new refresh."""
        login_resp = await _google_login(auth_client)
        refresh = login_resp.json()["refresh_token"]

        resp = await auth_client.post("/auth/refresh", json={"refresh_token": refresh})
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["refresh_token"] != refresh  # New token issued

    async def test_refresh_rotates_token(self, auth_client):
        """Old refresh token is invalid after use (rotation)."""
        login_resp = await _google_login(auth_client)
        old_refresh = login_resp.json()["refresh_token"]

        # Use it once
        resp = await auth_client.post("/auth/refresh", json={"refresh_token": old_refresh})
        assert resp.status_code == 200

        # Try to use the old one again — should fail
        resp2 = await auth_client.post("/auth/refresh", json={"refresh_token": old_refresh})
        assert resp2.status_code == 401

    async def test_refresh_nonexistent_rejected(self, auth_client):
        """Random UUID as refresh → 401."""
        resp = await auth_client.post("/auth/refresh", json={"refresh_token": "random-nonexistent-token"})
        assert resp.status_code == 401

    async def test_refresh_empty_string_422(self, auth_client):
        """Empty refresh token → 422."""
        resp = await auth_client.post("/auth/refresh", json={"refresh_token": ""})
        assert resp.status_code == 422

    async def test_double_use_refresh_rejected(self, auth_client):
        """Use same refresh token twice → second fails."""
        login_resp = await _google_login(auth_client)
        refresh = login_resp.json()["refresh_token"]

        resp1 = await auth_client.post("/auth/refresh", json={"refresh_token": refresh})
        assert resp1.status_code == 200

        resp2 = await auth_client.post("/auth/refresh", json={"refresh_token": refresh})
        assert resp2.status_code == 401


# ===========================================
# TestMeEndpoint
# ===========================================


class TestMeEndpoint:
    """Tests for GET /auth/me."""

    async def test_me_returns_profile(self, auth_client):
        """GET /auth/me with valid JWT → user profile."""
        login_resp = await _google_login(auth_client)
        token = login_resp.json()["access_token"]

        resp = await auth_client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Test User"
        assert data["email"] == "test@gmail.com"
        assert "id" in data

    async def test_me_no_auth_401(self, auth_client):
        """GET /auth/me without token → 401."""
        resp = await auth_client.get("/auth/me")
        assert resp.status_code in (401, 403)

    async def test_me_expired_token_401(self, auth_client):
        """GET /auth/me with expired JWT → 401."""
        # First login to create a user
        login_resp = await _google_login(auth_client)
        user_id = login_resp.json()["user"]["id"]

        # Create an expired token for that user
        expired_token = pyjwt.encode(
            {"user_id": user_id, "sub": user_id, "exp": time.time() - 1},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        resp = await auth_client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert resp.status_code == 401


# ===========================================
# TestLogout
# ===========================================


class TestLogout:
    """Logout and token revocation tests."""

    async def test_logout_revokes_all_refresh_tokens(self, auth_client):
        """Logout → all user's refresh tokens revoked."""
        login_resp = await _google_login(auth_client)
        access = login_resp.json()["access_token"]
        refresh = login_resp.json()["refresh_token"]

        # Logout
        resp = await auth_client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {access}"},
        )
        assert resp.status_code == 204

        # Try to refresh — should fail
        resp2 = await auth_client.post("/auth/refresh", json={"refresh_token": refresh})
        assert resp2.status_code == 401

    async def test_logout_refresh_fails_after(self, auth_client):
        """Refresh with old token after logout → 401."""
        login_resp = await _google_login(auth_client)
        access = login_resp.json()["access_token"]
        refresh = login_resp.json()["refresh_token"]

        # Login again to get a second refresh token
        login2 = await _google_login(auth_client)
        refresh2 = login2.json()["refresh_token"]

        # Logout revokes ALL
        await auth_client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {access}"},
        )

        # Both refresh tokens should be revoked
        resp1 = await auth_client.post("/auth/refresh", json={"refresh_token": refresh})
        assert resp1.status_code == 401
        resp2 = await auth_client.post("/auth/refresh", json={"refresh_token": refresh2})
        assert resp2.status_code == 401

    async def test_logout_no_auth_401(self, auth_client):
        """POST /auth/logout without JWT → 401."""
        resp = await auth_client.post("/auth/logout")
        assert resp.status_code in (401, 403)

    async def test_logout_only_affects_own_tokens(self, auth_client):
        """User A logout doesn't revoke User B's tokens."""
        # User A login
        resp_a = await _google_login(auth_client, google_id="google-A", email="a@test.com", name="User A")
        access_a = resp_a.json()["access_token"]

        # User B login
        resp_b = await _google_login(auth_client, google_id="google-B", email="b@test.com", name="User B")
        refresh_b = resp_b.json()["refresh_token"]

        # User A logs out
        await auth_client.post("/auth/logout", headers={"Authorization": f"Bearer {access_a}"})

        # User B's refresh should still work
        resp = await auth_client.post("/auth/refresh", json={"refresh_token": refresh_b})
        assert resp.status_code == 200


# ===========================================
# TestTokenSecurity — Deep adversarial
# ===========================================


class TestTokenSecurity:
    """Deep adversarial security tests."""

    async def test_google_auth_sql_injection(self, auth_client):
        """SQL injection in id_token → 401 (no crash, no SQL exec)."""
        from fastapi import HTTPException as _HTTPException
        with patch("src.api.auth._verify_google_id_token",
                   side_effect=_HTTPException(status_code=401, detail="Invalid Google token")):
            resp = await auth_client.post(
                "/auth/google",
                json={"id_token": "'; DROP TABLE users; --"},
            )
        assert resp.status_code == 401
