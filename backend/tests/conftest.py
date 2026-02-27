"""
Test Configuration and Fixtures

Provides in-memory SQLite database, test client, and service fixtures.
"""

import time

import jwt as pyjwt
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.db.base import Base
from src.db.models import User, Ride, Speaker, Alert, RefreshToken  # noqa: F401 — register models
from src.core.types import RideStatus, ThreatLevel, SpeakerRole
from src.services.ride_service import RideService
from src.services.speaker_service import SpeakerService
from src.services.notification import NotificationService, ConsoleNotificationBackend


# ===========================================
# Database Fixtures
# ===========================================

@pytest_asyncio.fixture
async def db_engine():
    """Create an in-memory SQLite async engine for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    """Create an async database session for testing."""
    session_factory = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async with session_factory() as session:
        yield session
        await session.rollback()


# ===========================================
# Service Fixtures
# ===========================================

@pytest_asyncio.fixture
async def ride_service(db_session):
    """RideService with test database session."""
    return RideService(db_session)


@pytest_asyncio.fixture
async def speaker_service(db_session):
    """SpeakerService with test database session."""
    return SpeakerService(db_session)


@pytest.fixture
def notification_service():
    """NotificationService with console backend for testing."""
    return NotificationService([ConsoleNotificationBackend()])


# ===========================================
# JWT Test Helper
# ===========================================

def make_test_jwt(user_id: str = "test-user-id", expired: bool = False, **extra_claims) -> str:
    """Generate a valid JWT for testing.

    Args:
        user_id: User ID to embed in the token.
        expired: If True, creates a token that expired 1 hour ago.
        **extra_claims: Additional claims to include in the payload.
    """
    from src.core import settings
    now = time.time()
    payload = {
        "user_id": user_id,
        "sub": user_id,
        "iat": now,
        "exp": now - 3600 if expired else now + 3600,
        **extra_claims,
    }
    return pyjwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


# ===========================================
# Test Data Helpers
# ===========================================

@pytest_asyncio.fixture
async def test_user(db_session):
    """Create a test user and return it."""
    user = User(
        id="test-user-id",
        email="test@example.com",
        name="Test User",
        emergency_contacts=[
            {"name": "Emergency Contact 1", "phone": "+919876543210", "relationship": "family"},
        ],
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_user_2(db_session):
    """Create a second test user (for authorization tests)."""
    user = User(
        id="other-user-id",
        email="other@example.com",
        name="Other User",
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_ride(db_session, test_user):
    """Create an active test ride."""
    ride = Ride(
        user_id=test_user.id,
        status=RideStatus.ACTIVE,
    )
    db_session.add(ride)
    await db_session.flush()
    await db_session.refresh(ride)
    return ride


@pytest_asyncio.fixture
async def test_pending_ride(db_session, test_user):
    """Create a pending test ride."""
    ride = Ride(
        user_id=test_user.id,
        status=RideStatus.PENDING,
    )
    db_session.add(ride)
    await db_session.flush()
    await db_session.refresh(ride)
    return ride


@pytest_asyncio.fixture
async def test_alert(db_session, test_ride):
    """Create an active test alert."""
    alert = Alert(
        ride_id=test_ride.id,
        threat_level=ThreatLevel.HIGH,
        threat_score=0.85,
        trigger_reason="test_trigger",
        is_active=True,
    )
    db_session.add(alert)
    await db_session.flush()
    await db_session.refresh(alert)
    return alert


# ===========================================
# FastAPI Test Client
# ===========================================

@pytest_asyncio.fixture
async def app(db_engine):
    """
    Create a FastAPI test app with test database.

    Overrides the DB dependency to use our in-memory test database,
    and disables pipeline initialization.
    """
    from src.main import app as _app
    from src.api.deps import get_db, get_current_user_id, get_notification_service

    # Create session factory for test DB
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

    async def override_get_current_user_id():
        return "test-user-id"

    def override_get_notification_service():
        return NotificationService([ConsoleNotificationBackend()])

    _app.dependency_overrides[get_db] = override_get_db
    _app.dependency_overrides[get_current_user_id] = override_get_current_user_id
    _app.dependency_overrides[get_notification_service] = override_get_notification_service

    yield _app

    _app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(app):
    """Async HTTP test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
