"""
Rides API Endpoint Tests

Tests for /api/v1/rides endpoints using the test client.
"""

import pytest
from src.core.types import RideStatus


class TestCreateRide:
    """Tests for POST /api/v1/rides."""

    async def test_create_ride(self, client):
        resp = await client.post("/api/v1/rides", json={})
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert data["user_id"] == "test-user-id"
        assert data["id"] is not None

    async def test_create_ride_with_vehicle(self, client):
        resp = await client.post(
            "/api/v1/rides",
            json={
                "vehicle_info": {
                    "license_plate": "MH01AB1234",
                    "color": "white",
                    "driver_name": "Test Driver",
                }
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["vehicle_info"]["license_plate"] == "MH01AB1234"


class TestGetRide:
    """Tests for GET /api/v1/rides/{id}."""

    async def test_get_ride(self, client):
        # Create a ride first
        create_resp = await client.post("/api/v1/rides", json={})
        ride_id = create_resp.json()["id"]

        resp = await client.get(f"/api/v1/rides/{ride_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == ride_id

    async def test_get_ride_not_found(self, client):
        resp = await client.get("/api/v1/rides/nonexistent-id")
        assert resp.status_code == 404


class TestListRides:
    """Tests for GET /api/v1/rides."""

    async def test_list_rides_empty(self, client):
        resp = await client.get("/api/v1/rides")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["rides"] == []

    async def test_list_rides_with_data(self, client):
        # Create a ride (second may conflict if active ride exists)
        await client.post("/api/v1/rides", json={})

        resp = await client.get("/api/v1/rides")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        assert len(data["rides"]) >= 1


class TestStartRide:
    """Tests for POST /api/v1/rides/{id}/start."""

    async def test_start_ride(self, client):
        create_resp = await client.post("/api/v1/rides", json={})
        ride_id = create_resp.json()["id"]

        resp = await client.post(f"/api/v1/rides/{ride_id}/start")
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    async def test_start_active_ride_fails(self, client):
        create_resp = await client.post("/api/v1/rides", json={})
        ride_id = create_resp.json()["id"]

        # Start once
        await client.post(f"/api/v1/rides/{ride_id}/start")

        # Start again should fail
        resp = await client.post(f"/api/v1/rides/{ride_id}/start")
        assert resp.status_code in [400, 409]


class TestEndRide:
    """Tests for DELETE /api/v1/rides/{id}."""

    async def test_end_active_ride(self, client):
        create_resp = await client.post("/api/v1/rides", json={})
        ride_id = create_resp.json()["id"]

        # Start the ride
        await client.post(f"/api/v1/rides/{ride_id}/start")

        # End the ride
        resp = await client.delete(f"/api/v1/rides/{ride_id}")
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"


class TestGetActiveRide:
    """Tests for GET /api/v1/rides/active/current."""

    async def test_no_active_ride(self, client):
        resp = await client.get("/api/v1/rides/active/current")
        assert resp.status_code == 200
        assert resp.json() is None

    async def test_has_active_ride(self, client):
        create_resp = await client.post("/api/v1/rides", json={})
        ride_id = create_resp.json()["id"]
        await client.post(f"/api/v1/rides/{ride_id}/start")

        resp = await client.get("/api/v1/rides/active/current")
        assert resp.status_code == 200
        assert resp.json()["id"] == ride_id
        assert resp.json()["status"] == "active"
