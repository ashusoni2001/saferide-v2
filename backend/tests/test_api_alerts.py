"""
Alerts API Endpoint Tests

Tests for /api/v1/rides/{ride_id}/alert endpoints.
"""

import pytest


class TestTriggerAlert:
    """Tests for POST /api/v1/rides/{ride_id}/alert."""

    async def _create_active_ride(self, client):
        """Helper: create and start a ride."""
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")
        return ride_id

    async def test_trigger_alert(self, client):
        ride_id = await self._create_active_ride(client)
        resp = await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "SOS button pressed", "threat_level": "critical"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["is_active"] is True
        assert data["ride_id"] == ride_id
        assert data["threat_level"] == "critical"

    async def test_trigger_alert_ride_not_found(self, client):
        resp = await client.post(
            "/api/v1/rides/nonexistent/alert",
            json={"reason": "test"},
        )
        assert resp.status_code == 404

    async def test_trigger_alert_completed_ride(self, client):
        ride_id = await self._create_active_ride(client)
        # End the ride
        await client.delete(f"/api/v1/rides/{ride_id}")
        # Try to trigger alert on completed ride
        resp = await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "test"},
        )
        assert resp.status_code == 400


class TestCancelAlert:
    """Tests for PUT /api/v1/rides/{ride_id}/alert/cancel."""

    async def _create_alert(self, client):
        """Helper: create active ride with alert."""
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")
        await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "test", "threat_level": "high"},
        )
        return ride_id

    async def test_cancel_alert(self, client):
        ride_id = await self._create_alert(client)
        resp = await client.put(
            f"/api/v1/rides/{ride_id}/alert/cancel",
            json={"reason": "I am safe"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_active"] is False
        assert data["is_cancelled"] is True
        assert data["cancelled_by_user"] is True

    async def test_cancel_no_active_alert(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        resp = await client.put(
            f"/api/v1/rides/{ride_id}/alert/cancel",
            json={},
        )
        assert resp.status_code == 404


class TestListAlerts:
    """Tests for GET /api/v1/rides/{ride_id}/alerts."""

    async def test_list_alerts_empty(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        resp = await client.get(f"/api/v1/rides/{ride_id}/alerts")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_list_alerts_with_data(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        # Trigger an alert
        await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "test"},
        )

        resp = await client.get(f"/api/v1/rides/{ride_id}/alerts")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1


class TestGetActiveAlert:
    """Tests for GET /api/v1/rides/{ride_id}/alert/active."""

    async def test_no_active_alert(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        resp = await client.get(f"/api/v1/rides/{ride_id}/alert/active")
        assert resp.status_code == 200
        assert resp.json() is None

    async def test_has_active_alert(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "test", "threat_level": "high"},
        )

        resp = await client.get(f"/api/v1/rides/{ride_id}/alert/active")
        assert resp.status_code == 200
        data = resp.json()
        assert data is not None
        assert data["is_active"] is True


class TestEscalateAlert:
    """Tests for POST /api/v1/rides/{ride_id}/alert/escalate."""

    async def test_escalate_alert(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")
        await client.post(
            f"/api/v1/rides/{ride_id}/alert",
            json={"reason": "test"},
        )

        resp = await client.post(f"/api/v1/rides/{ride_id}/alert/escalate")
        assert resp.status_code == 200
        data = resp.json()
        assert data["escalated_to_emergency"] is True
        assert data["threat_level"] == "critical"

    async def test_escalate_no_alert(self, client):
        resp = await client.post("/api/v1/rides", json={})
        ride_id = resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        resp = await client.post(f"/api/v1/rides/{ride_id}/alert/escalate")
        assert resp.status_code == 404
