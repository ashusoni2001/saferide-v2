"""
Authentication & Dependency Tests

Tests for JWT validation, dev mode bypass, and dependency injection.
"""

import time
import pytest
import jwt
from fastapi import HTTPException
from src.core import settings


class TestDevModeAuth:
    """Tests for development mode authentication behavior."""

    async def test_dev_mode_no_token(self):
        """Dev mode with no credentials returns test-user-id."""
        from src.api.deps import get_current_user_id

        # In dev mode with no credentials, should return test user
        assert settings.is_development
        result = await get_current_user_id(credentials=None)
        assert result == "test-user-id"

    async def test_dev_mode_raw_token(self):
        """Dev mode accepts raw token as user_id."""
        from src.api.deps import get_current_user_id
        from fastapi.security import HTTPAuthorizationCredentials

        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="my-custom-user-id"
        )
        result = await get_current_user_id(credentials=creds)
        assert result == "my-custom-user-id"

    async def test_dev_mode_jwt_token(self):
        """Dev mode decodes valid JWT first."""
        from src.api.deps import get_current_user_id
        from fastapi.security import HTTPAuthorizationCredentials

        token = jwt.encode(
            {"user_id": "jwt-user-123", "exp": time.time() + 3600},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=token
        )
        result = await get_current_user_id(credentials=creds)
        assert result == "jwt-user-123"

    async def test_expired_token_in_dev_falls_back(self):
        """Dev mode: expired JWT falls back to raw token as user_id."""
        from src.api.deps import get_current_user_id
        from fastapi.security import HTTPAuthorizationCredentials

        token = jwt.encode(
            {"user_id": "expired-user", "exp": time.time() - 3600},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=token
        )
        # In dev mode, falls back to raw token
        result = await get_current_user_id(credentials=creds)
        assert result == token  # Raw token returned as user_id

    async def test_dev_mode_empty_token_rejected(self):
        """Dev mode rejects empty string token."""
        from src.api.deps import get_current_user_id
        from fastapi.security import HTTPAuthorizationCredentials

        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=""
        )
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user_id(credentials=creds)
        assert exc_info.value.status_code == 401
        assert "Empty token" in exc_info.value.detail

    async def test_dev_mode_whitespace_token_rejected(self):
        """Dev mode rejects whitespace-only token."""
        from src.api.deps import get_current_user_id
        from fastapi.security import HTTPAuthorizationCredentials

        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="   "
        )
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user_id(credentials=creds)
        assert exc_info.value.status_code == 401
        assert "Empty token" in exc_info.value.detail

    async def test_optional_user_no_token(self):
        """Optional auth with no token returns None."""
        from src.api.deps import get_optional_user_id

        result = await get_optional_user_id(credentials=None)
        assert result is None
