# app/tests/test_game_router.py

from app.routers.auth_router import verify_token

FAKE_USER_ID = "test_user"

def test_list_games_requires_authentication(client):
    resp = client.get(f"/api/games/{FAKE_USER_ID}")

    assert resp.status_code == 401


def test_add_game_requires_authentication(client):
    resp = client.post(
        f"/api/games/{FAKE_USER_ID}",
        json={"appid": 1, "name": "Jogo de teste"},
    )

    assert resp.status_code == 401


def test_user_cannot_read_another_users_games(client):
    client.app.dependency_overrides[verify_token] = lambda: {"uid": "authenticated_user"}
    try:
        resp = client.get("/api/games/another_user")
    finally:
        client.app.dependency_overrides.pop(verify_token, None)

    assert resp.status_code == 403
