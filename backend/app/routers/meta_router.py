from fastapi import APIRouter, HTTPException, Depends
from .. import database
from ..models.meta_model import MetaModel
from ..schemas.meta_schema import MetaCreate, MetaUpdate
from .auth_router import verify_user_access

router = APIRouter(
    prefix="/metas",
    tags=["Metas"]
)

db = database.db

@router.get("/{user_id}")
def list_metas(user_id: str, token: dict = Depends(verify_user_access)):
    return MetaModel.list_metas(user_id)

@router.post("/{user_id}")
def create_meta(
    user_id: str,
    meta: MetaCreate,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = db.collection("users").document(user_id).collection("metas").document()
        meta_data = meta.model_dump(mode="json")
        meta_data.update({
            "id": ref.id,
            "progresso_atual": "0",
            "percentual": 0,
            "status": "EM_ANDAMENTO",
        })
        ref.set(meta_data)
        return meta_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{user_id}/{meta_id}")
def update_meta(
    user_id: str,
    meta_id: str,
    meta: MetaUpdate,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = db.collection("users").document(user_id).collection("metas").document(meta_id)
        if not ref.get().exists:
            raise HTTPException(status_code=404, detail="Meta não encontrada.")
        update_data = meta.model_dump(exclude_unset=True, mode="json")
        if not update_data:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")
        ref.update(update_data)
        return {"message": "Meta atualizada com sucesso!"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{user_id}/{meta_id}")
def delete_meta(
    user_id: str,
    meta_id: str,
    token: dict = Depends(verify_user_access),
):
    try:
        ref = db.collection("users").document(user_id).collection("metas").document(meta_id)
        if not ref.get().exists:
            raise HTTPException(status_code=404, detail="Meta não encontrada.")
        ref.delete()
        return {"message": "Meta deletada com sucesso!"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
