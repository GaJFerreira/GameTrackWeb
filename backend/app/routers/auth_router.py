from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from firebase_admin import auth
import requests
from typing import Optional
from ..config import settings
from ..schemas.user_schema import UserCreate
from ..services import user_service, steam_services

router = APIRouter(prefix="/auth", tags=["Auth"])
security = HTTPBearer(auto_error=False)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    steam_id: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def verify_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Token ausente.")
    token = credentials.credentials
    try:
        decoded = auth.verify_id_token(token, clock_skew_seconds=30)
        return decoded
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")


def verify_user_access(
    user_id: str,
    current_user=Depends(verify_token),
):
    """Require a valid Firebase token belonging to the requested user."""
    if current_user.get("uid") != user_id:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    return current_user


def verify_admin_access(current_user=Depends(verify_token)):
    """Require the Firebase custom claim `admin: true`."""
    if current_user.get("admin") is not True:
        raise HTTPException(status_code=403, detail="Acesso restrito a administradores.")
    return current_user


def rollback_auth_account(user_record):
    if user_record is None:
        return
    try:
        auth.delete_user(user_record.uid)
    except Exception as rollback_error:
        print(f"Falha ao remover conta Firebase criada parcialmente: {rollback_error}")


def sign_in_with_password(
    email: str, password: str, during_registration: bool = False
) -> dict:
    """Exchange Firebase email/password credentials for a browser session."""
    url = (
        "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
        f"?key={settings.firebase_web_api_key}"
    )
    try:
        resp = requests.post(
            url,
            json={"email": email, "password": password, "returnSecureToken": True},
            timeout=10,
        )
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível comunicar com o Firebase para iniciar a sessão.",
        ) from e

    if resp.status_code != 200:
        if during_registration:
            detail = "Não foi possível iniciar a sessão automática; o cadastro foi cancelado. Tente novamente."
        else:
            detail = "Email ou senha inválidos."
        raise HTTPException(status_code=400, detail=detail)

    return {
        "id_token": data["idToken"],
        "refresh_token": data["refreshToken"],
        "expires_in": data["expiresIn"],
    }


# ============================================================
# REGISTER COM VALIDAÇÃO DE STEAM ID
# ============================================================
@router.post("/register")
async def register_user(body: RegisterRequest, background_tasks: BackgroundTasks):

    # 1) VALIDA O STEAM ID ANTES DE QUALQUER COISA
    user_firebase = None
    try:
        await steam_services.validate_steam_id(body.steam_id)
    except HTTPException as e:
        raise e
    except Exception:
        raise HTTPException(status_code=400, detail="Steam ID inválido.")

    try:
        # 2) CRIA O USUÁRIO NO FIREBASE
        user_firebase = auth.create_user(
            email=body.email,
            password=body.password,
            display_name=body.steam_id
        )

        # Return a Firebase browser session with the registration response, so
        # the frontend does not need a second login request after account creation.
        session = sign_in_with_password(
            body.email, body.password, during_registration=True
        )

        # 3) CRIA OBJETO PARA SALVAR NO BANCO LOCAL
        user_data_service = UserCreate(
            email=body.email,
            steam_id=body.steam_id,
            personaname=body.steam_id,
        )

        # 4) SALVA NO BANCO VIA SERVICE
        result = user_service.register_user_db(
            user_data_service,
            user_id_firebase=user_firebase.uid
        )

        # 5) AGENDA A SINCRONIZAÇÃO EM BACKGROUND
        print(f"Agendando sincronização em background para {user_firebase.uid}...")
        background_tasks.add_task(
            steam_services.sync_steam_library,
            user_id=user_firebase.uid,
            steam_id=body.steam_id
        )

        return {
            "message": "Conta criada! Seus jogos aparecerão na biblioteca em breve.",
            "uid": user_firebase.uid,
            "background_sync": "Iniciado",
            **session,
        }

    except HTTPException as e:
        rollback_auth_account(user_firebase)
        raise e
    except Exception as e:
        rollback_auth_account(user_firebase)
        print(f"Erro no registro: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# LOGIN
# ============================================================
@router.post("/login")
def login_user(body: LoginRequest):
    return sign_in_with_password(body.email, body.password)


# ============================================================
# ME
# ============================================================
@router.get("/me")
def me(current_user=Depends(verify_token)):
    return {"message": "Token válido.", "user": current_user}
