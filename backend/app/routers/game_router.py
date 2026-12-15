from fastapi import APIRouter, HTTPException, Depends
from .. import database
from ..schemas.game_schema import GameCreate
from ..services.steam_services import enrich_game_with_store_details
from .auth_router import verify_user_access

router = APIRouter(
    prefix="/games",
    tags=["Jogos"]
)

db = database.db


@router.get("/{user_id}")
def list_games(user_id: str, token: dict = Depends(verify_user_access)):
    docs = db.collection("users").document(user_id).collection("games").stream()
    return [doc.to_dict() for doc in docs]


@router.post("/{user_id}")
def add_game(
    user_id: str,
    game: GameCreate,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = (
            db.collection("users")
            .document(user_id)
            .collection("games")
            .document(str(game.appid))
        )
        game_data = game.model_dump(exclude_unset=True)
        game_data = enrich_game_with_store_details(game_data)
        if not game_data.get("name"):
            raise HTTPException(
                status_code=422,
                detail="Nome ausente. Informe um nome ou use um AppID encontrado na Steam Store.",
            )
        ref.set(game_data, merge=True)
        return {"message": "Jogo adicionado com sucesso!", "id": ref.id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{user_id}/{game_id}")
def update_game(
    user_id: str,
    game_id: str,
    game: dict,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = db.collection("users").document(user_id).collection("games").document(game_id)
        if not ref.get().exists:
            raise HTTPException(status_code=404, detail="Jogo não encontrado.")
        ref.update(game)
        return {"message": "Jogo atualizado com sucesso!"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{user_id}/{game_id}")
def delete_game(
    user_id: str,
    game_id: str,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = db.collection("users").document(user_id).collection("games").document(game_id)
        if not ref.get().exists:
            raise HTTPException(status_code=404, detail="Jogo não encontrado.")
        ref.delete()
        return {"message": "Jogo deletado com sucesso!"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{user_id}/{game_id}")
def get_game(user_id: str, game_id: str, token: dict = Depends(verify_user_access)):
    """
    Busca os detalhes de um único jogo da biblioteca do utilizador.
    Essencial para a página de Detalhes do frontend.
    """
    # Verifica se o utilizador está a tentar aceder aos seus próprios dados
    try:
        # Busca o documento específico na coleção "games"
        doc_ref = db.collection("users").document(user_id).collection("games").document(game_id)
        doc = doc_ref.get()
        
        if not doc.exists:
            raise HTTPException(status_code=404, detail="Jogo não encontrado.")
            
        # Retorna os dados do jogo
        return doc.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
