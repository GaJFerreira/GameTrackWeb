from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

FAKE_USER = "test_user"
FAKE_STEAM = "12345678900000000"


def test_steam_sync_requires_authentication():
    resp = client.post(f"/api/steam/sync/{FAKE_USER}/{FAKE_STEAM}")

    assert resp.status_code == 401
