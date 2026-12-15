# app/tests/test_recommendations_router.py

FAKE_USER_ID = "test_user"

def test_recommendations_require_authentication(client):
    resp = client.get(f"/api/recommendations/{FAKE_USER_ID}")

    assert resp.status_code == 401
