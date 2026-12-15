# app/tests/test_user_router.py

from app.routers.auth_router import verify_token

FAKE_USER = "test_user"

def test_list_users_requires_authentication(client):
    resp = client.get("/api/users/")
    assert resp.status_code == 401


def test_get_user_requires_authentication(client):
    resp = client.get(f"/api/users/{FAKE_USER}")

    assert resp.status_code == 401


def test_user_cannot_read_another_users_profile(client):
    client.app.dependency_overrides[verify_token] = lambda: {"uid": "authenticated_user"}
    try:
        resp = client.get("/api/users/another_user")
    finally:
        client.app.dependency_overrides.pop(verify_token, None)

    assert resp.status_code == 403


def test_non_admin_cannot_list_users(client):
    client.app.dependency_overrides[verify_token] = lambda: {"uid": "authenticated_user"}
    try:
        resp = client.get("/api/users/")
    finally:
        client.app.dependency_overrides.pop(verify_token, None)

    assert resp.status_code == 403
