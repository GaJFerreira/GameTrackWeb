# app/tests/test_user_router.py

from fastapi.routing import APIRoute
from app.routers.auth_router import verify_token

FAKE_USER = "test_user"

def _find_route(client, contains, method):
    contains = contains.lower()
    method = method.upper()
    for route in client.app.routes:
        if isinstance(route, APIRoute):
            if contains in route.path.lower() and method in route.methods:
                return route.path
    return None


def test_list_users_requires_authentication(client):
    path = _find_route(client, "/users", "GET")
    assert path is not None, "Rota GET /users não encontrada"

    resp = client.get(path)
    assert resp.status_code == 401


def test_get_user_requires_authentication(client):
    path = _find_route(client, "/users/", "GET")
    assert path is not None, "Rota GET /users/{user_id} não encontrada"

    final_path = path + FAKE_USER
    resp = client.get(final_path)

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
