"""
Authentication Tests — Aggressive JWT Validation

Tests JWT parsing in deps.py with adversarial inputs:
- Valid tokens, expired tokens, forged tokens
- Algorithm confusion attacks (alg:none, HS384)
- Missing/empty/null claims
- SQL injection, overflow, unicode in tokens
- Verification that all dev bypasses are eliminated
"""

import base64
import json
import time

import jwt as pyjwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from src.core import settings
from tests.conftest import make_test_jwt


# ===========================================
# TestJWTValidation — Happy path + boundary
# ===========================================


class TestJWTValidation:
    """Test JWT validation in get_current_user_id()."""

    async def test_valid_jwt_accepted(self):
        """Valid JWT with correct secret and user_id → accepted."""
        from src.api.deps import get_current_user_id

        token = make_test_jwt("user-123")
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        result = await get_current_user_id(credentials=creds)
        assert result == "user-123"

    async def test_expired_jwt_rejected(self):
        """JWT expired 1 second ago → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": "u1", "exp": time.time() - 1},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_future_iat_rejected(self):
        """JWT with iat far in the future → 401 (PyJWT validates iat)."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": "u1", "iat": time.time() + 3600, "exp": time.time() + 7200},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_no_credentials_rejected(self):
        """No Bearer header → 401."""
        from src.api.deps import get_current_user_id

        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=None)
        assert exc.value.status_code == 401

    async def test_empty_token_rejected(self):
        """Empty string token → 401."""
        from src.api.deps import get_current_user_id

        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="")
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_whitespace_token_rejected(self):
        """Whitespace-only token → 401."""
        from src.api.deps import get_current_user_id

        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="   ")
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_optional_user_no_token(self):
        """Optional auth with no token returns None."""
        from src.api.deps import get_optional_user_id

        result = await get_optional_user_id(credentials=None)
        assert result is None


# ===========================================
# TestJWTAttacks — Adversarial forge/bypass
# ===========================================


class TestJWTAttacks:
    """Adversarial tests trying to forge or bypass JWT validation."""

    async def test_wrong_secret_rejected(self):
        """JWT signed with a different secret → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": "u1", "exp": time.time() + 3600},
            "completely-different-secret",
            algorithm="HS256",
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_none_algorithm_attack(self):
        """JWT with alg:none (classic CVE-2015-9235 bypass) → 401."""
        from src.api.deps import get_current_user_id

        # Manually craft an alg:none token
        header = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=")
        payload = base64.urlsafe_b64encode(json.dumps({"user_id": "attacker", "exp": time.time() + 3600}).encode()).rstrip(b"=")
        token = f"{header.decode()}.{payload.decode()}."

        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_hs384_algorithm_rejected(self):
        """JWT with HS384 (not our configured HS256) → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": "u1", "exp": time.time() + 3600},
            settings.jwt_secret,
            algorithm="HS384",
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_missing_user_id_claim(self):
        """Valid JWT signature but no user_id in payload → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"sub": "u1", "exp": time.time() + 3600},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_empty_user_id_claim(self):
        """user_id: '' in payload → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": "", "exp": time.time() + 3600},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_null_user_id_claim(self):
        """user_id: null in payload → 401."""
        from src.api.deps import get_current_user_id

        token = pyjwt.encode(
            {"user_id": None, "exp": time.time() + 3600},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_raw_string_not_jwt(self):
        """Plain string 'my-user-id' (not JWT format) → 401, NOT returned as user_id."""
        from src.api.deps import get_current_user_id

        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="my-user-id")
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_base64_garbage(self):
        """Random base64 that resembles JWT structure → 401."""
        from src.api.deps import get_current_user_id

        fake = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkw.garbage"
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=fake)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_truncated_jwt(self):
        """Valid JWT with last 10 chars chopped off → 401."""
        from src.api.deps import get_current_user_id

        token = make_test_jwt("u1")
        truncated = token[:-10]
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=truncated)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_sql_injection_in_token(self):
        """SQL injection string as token → 401, no crash."""
        from src.api.deps import get_current_user_id

        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="' OR 1=1 --"
        )
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_extremely_long_token(self):
        """100KB random string → 401, no OOM/crash."""
        from src.api.deps import get_current_user_id

        huge_token = "A" * 100_000
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=huge_token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_unicode_token(self):
        """Unicode/emoji in token → 401, no crash."""
        from src.api.deps import get_current_user_id

        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="Bearer \U0001f4a9\u202e\u0000admin"
        )
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401


# ===========================================
# TestDevBypassEliminated — Verify old holes sealed
# ===========================================


class TestDevBypassEliminated:
    """Verify that ALL dev-mode auth bypasses are removed."""

    async def test_no_dev_bypass_without_token(self):
        """No credentials in dev mode → 401 (NOT 'test-user-id')."""
        from src.api.deps import get_current_user_id

        assert settings.is_development  # We run tests in dev mode
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=None)
        assert exc.value.status_code == 401

    async def test_no_raw_token_fallback(self):
        """Raw string in dev mode → 401 (NOT accepted as user_id)."""
        from src.api.deps import get_current_user_id

        assert settings.is_development
        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="my-custom-user-id"
        )
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401

    async def test_expired_jwt_no_fallback(self):
        """Expired JWT in dev mode → 401 (NOT raw token returned)."""
        from src.api.deps import get_current_user_id

        assert settings.is_development
        token = make_test_jwt("u1", expired=True)
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with pytest.raises(HTTPException) as exc:
            await get_current_user_id(credentials=creds)
        assert exc.value.status_code == 401
