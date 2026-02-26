"""
Speakers API Endpoint Tests

Tests for /api/v1/speakers endpoints.
"""

import pytest


class TestCreateSpeaker:
    """Tests for POST /api/v1/speakers."""

    async def test_create_speaker(self, client):
        resp = await client.post(
            "/api/v1/speakers",
            json={"role": "passenger", "name": "Test Passenger"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["role"] == "passenger"
        assert data["name"] == "Test Passenger"
        assert data["is_enrolled"] is False

    async def test_create_driver_speaker(self, client):
        resp = await client.post(
            "/api/v1/speakers",
            json={"role": "driver", "name": "Test Driver"},
        )
        assert resp.status_code == 201
        assert resp.json()["role"] == "driver"


class TestListSpeakers:
    """Tests for GET /api/v1/speakers."""

    async def test_list_speakers_empty(self, client):
        resp = await client.get("/api/v1/speakers")
        assert resp.status_code == 200
        data = resp.json()
        assert data["speakers"] == []

    async def test_list_speakers_with_data(self, client):
        await client.post(
            "/api/v1/speakers",
            json={"role": "passenger", "name": "P1"},
        )
        await client.post(
            "/api/v1/speakers",
            json={"role": "driver", "name": "D1"},
        )

        resp = await client.get("/api/v1/speakers")
        assert resp.status_code == 200
        assert len(resp.json()["speakers"]) == 2


class TestGetSpeaker:
    """Tests for GET /api/v1/speakers/{id}."""

    async def test_get_speaker(self, client):
        create_resp = await client.post(
            "/api/v1/speakers",
            json={"role": "passenger", "name": "Test"},
        )
        speaker_id = create_resp.json()["id"]

        resp = await client.get(f"/api/v1/speakers/{speaker_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == speaker_id

    async def test_get_speaker_not_found(self, client):
        resp = await client.get("/api/v1/speakers/nonexistent")
        assert resp.status_code == 404


class TestDeleteSpeaker:
    """Tests for DELETE /api/v1/speakers/{id}."""

    async def test_delete_speaker(self, client):
        create_resp = await client.post(
            "/api/v1/speakers",
            json={"role": "passenger", "name": "ToDelete"},
        )
        speaker_id = create_resp.json()["id"]

        resp = await client.delete(f"/api/v1/speakers/{speaker_id}")
        assert resp.status_code in [200, 204]

        # Verify deleted
        get_resp = await client.get(f"/api/v1/speakers/{speaker_id}")
        assert get_resp.status_code == 404

    async def test_delete_nonexistent(self, client):
        resp = await client.delete("/api/v1/speakers/nonexistent")
        assert resp.status_code == 404
