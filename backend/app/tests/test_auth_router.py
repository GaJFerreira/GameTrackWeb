# app/tests/test_auth_router.py

def test_login_returns_400_with_invalid_credentials(client, monkeypatch):
    class FirebaseErrorResponse:
        status_code = 400

        @staticmethod
        def json():
            return {"error": {"message": "INVALID_PASSWORD"}}

    monkeypatch.setattr(
        "app.routers.auth_router.requests.post",
        lambda *args, **kwargs: FirebaseErrorResponse(),
    )

    resp = client.post("/api/auth/login", json={
        "email": "naoexiste@teste.com",
        "password": "senhaerrada"
    })

    assert resp.status_code == 400


def test_register_returns_400_when_invalid_email(client):
    resp = client.post("/api/auth/register", json={
        "email": "email_invalido",
        "password": "123456"
    })

    # EmailStr vai explodir 422 se JSON for inválido
    assert resp.status_code in {400, 422}
