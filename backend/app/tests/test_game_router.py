# app/tests/test_game_router.py

from fastapi.routing import APIRoute
from app.routers.auth_router import verify_token

FAKE_USER_ID = "test_user"

def _find_route(client, contains, method):
    contains = contains.lower()
    method = method.upper()
    for route in client.app.routes:
        if isinstance(route, APIRoute):
            if contains in route.path.lower() and method in route.methods:
                return route.path
    return None


def test_list_games_requires_authentication(client):
    path = _find_route(client, "/games/", "GET")
    assert path is not None, "Rota GET /games/{user_id} não encontrada"

    final_path = path.replace("{user_id}", FAKE_USER_ID)
    resp = client.get(final_path)

    assert resp.status_code == 401


def test_add_game_requires_authentication(client):
    path = _find_route(client, "/games/", "POST")
    assert path is not None, "Rota POST /games/{user_id} não encontrada"

    final_path = path.replace("{user_id}", FAKE_USER_ID)
    resp = client.post(final_path, json={"appid": 1, "name": "Jogo de teste"})

    assert resp.status_code == 401


def test_user_cannot_read_another_users_games(client):
    client.app.dependency_overrides[verify_token] = lambda: {"uid": "authenticated_user"}
    try:
        resp = client.get("/api/games/another_user")
    finally:
        client.app.dependency_overrides.pop(verify_token, None)

    assert resp.status_code == 403
