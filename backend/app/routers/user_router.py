from typing import List
from fastapi import APIRouter, HTTPException, Depends
from ..schemas.user_schema import User
from ..services import user_service, steam_services
from .auth_router import verify_admin_access, verify_token, verify_user_access

router = APIRouter(
    prefix="/users",
    tags=["Usuários"]
)


# Listing all user profiles is restricted to Firebase accounts with the
# custom claim `admin: true`.
@router.get("/", response_model=List[User])
def list_users(current_user=Depends(verify_admin_access)) -> List[User]:
    return user_service.get_all_users()


# ============================================================
# PEGAR DADOS DE UM USUÁRIO ESPECÍFICO
# ============================================================
@router.get("/{user_id}", response_model=User)
def get_user_data(user_id: str, current_user=Depends(verify_user_access)):

    user = user_service.get_user(user_id)

    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    return user


# ============================================================
# ATUALIZAR O STEAM ID DO USUÁRIO LOGADO
# ============================================================
@router.put("/me/steam-id")
async def update_steam_id(new_steam_id: str, current_user=Depends(verify_token)):

    # 1. Valida o novo Steam ID
    await steam_services.validate_steam_id(new_steam_id)

    # 2. Atualiza no banco (função síncrona, NÃO usar await)
    updated_user = user_service.update_user(
        current_user["uid"],   # UID do Firebase
        {"steam_id": new_steam_id}
    )

    if not updated_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    return {
        "message": "Steam ID atualizado com sucesso!",
        "steam_id": new_steam_id
    }
