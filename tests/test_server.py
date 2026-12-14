"""HTTP API tests with FastAPI's TestClient and the demo platform."""

import pytest
from fastapi.testclient import TestClient

from locsim.platforms.demo import DemoPlatform
from locsim.server import create_app
from locsim.service import LocationService

PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
JSON = {"Content-Type": "application/json"}


@pytest.fixture
def client():
    app = create_app(LocationService([DemoPlatform(delay=0)]), PORT)
    with TestClient(app, base_url=BASE) as test_client:
        yield test_client


def test_status(client):
    data = client.get("/api/status").json()
    assert data["app"]["name"] == "LocSim"
    assert len(data["devices"]) == 3


def test_simulate_and_restore(client):
    data = client.post("/api/location", json={"latitude": 48.85, "longitude": 2.29}).json()
    assert data["current"]["latitude"] == 48.85
    assert client.post("/api/location/restore", json={}).json()["current"] is None


def test_validation_errors_are_reported(client):
    response = client.post("/api/location", json={"latitude": 100, "longitude": 0})
    assert response.status_code == 422


def test_user_errors_are_400_with_a_message(client):
    response = client.post("/api/devices/select", json={"id": "nope"})
    assert response.status_code == 400
    assert "no longer connected" in response.json()["detail"]


def test_rejects_other_hosts(client):
    response = client.get("/api/status", headers={"Host": "evil.example"})
    assert response.status_code == 403


def test_rejects_cross_site_requests(client):
    response = client.post("/api/location/restore", json={}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403


def test_rejects_non_json_posts(client):
    response = client.post("/api/location/restore", content="{}", headers={"Content-Type": "text/plain"})
    assert response.status_code == 415
