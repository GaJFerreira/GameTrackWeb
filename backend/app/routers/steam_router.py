from fastapi import APIRouter, Path, HTTPException, BackgroundTasks, Depends
from ..services import user_service
from ..services import steam_services
from .auth_router import verify_user_access

router = APIRouter(
    prefix="/steam",
    tags=["Steam"]
)

@router.post("/sync/{user_id}/{steam_id}")
async def sync_user_steam_library(
    background_tasks: BackgroundTasks,
    user_id: str = Path(..., title="ID do Usuário no Firebase"),
    steam_id: str = Path(..., title="SteamID64 do usuário"),
    current_user: dict = Depends(verify_user_access),
):
    try:
        user = user_service.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        if str(user.steam_id) != str(steam_id):
            raise HTTPException(status_code=403, detail="Steam ID não pertence a este usuário.")

        background_tasks.add_task(steam_services.sync_steam_library, user_id, steam_id)
        
        return {
            "message": "Sincronização iniciada em segundo plano! Seus jogos aparecerão gradualmente.",
            "status": "processing"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao iniciar sincronização: {e}")
