import re

from .. import database
from ..schemas.meta_schema import MetaStatus, normalize_meta_type
from ..utils.steam_achievements import fetch_player_achievements, fetch_total_achievements

db = database.db


class MetaModel:
    @staticmethod
    def create_meta(user_id: str, meta_data: dict) -> str:
        ref = db.collection("users").document(user_id).collection("metas").document()
        ref.set(meta_data)
        return ref.id

    @staticmethod
    def update_meta(user_id: str, meta_id: str, meta_data: dict):
        ref = db.collection("users").document(user_id).collection("metas").document(meta_id)
        ref.update(meta_data)

    @staticmethod
    def delete_meta(user_id: str, meta_id: str):
        db.collection("users").document(user_id).collection("metas").document(meta_id).delete()

    @staticmethod
    def list_metas(user_id: str):
        snapshots = db.collection("users").document(user_id).collection("metas").stream()
        metas = []
        for snapshot in snapshots:
            data = snapshot.to_dict() or {}
            data.update({
                "id": snapshot.id,
                "game_name": data.get("game_name") or data.get("game") or "",
                "tipo": normalize_meta_type(data.get("tipo") or data.get("type")),
                "valor_meta": data.get("valor_meta") or data.get("target") or "",
                "data_limite": data.get("data_limite") or data.get("deadline"),
                "progresso_atual": data.get("progresso_atual") or "0",
                "percentual": data.get("percentual", data.get("progress", 0)) or 0,
            })
            status = str(data.get("status") or MetaStatus.em_andamento.value)
            data["status"] = status.strip().upper().replace(" ", "_")
            metas.append(data)
        return metas

    @staticmethod
    def update_one_meta(user_id: str, meta_id: str, meta_data: dict):
        ref = db.collection("users").document(user_id).collection("metas").document(meta_id)
        ref.update(meta_data)

    @staticmethod
    def update_goals(user_id: str):
        for meta in MetaModel.list_metas(user_id):
            meta_id = meta["id"]
            tipo = normalize_meta_type(meta.get("tipo"))
            game_name = meta.get("game_name")

            if not game_name:
                print(f"[Meta] Meta '{meta_id}' sem jogo associado.")
                continue

            game_docs = (
                db.collection("users")
                .document(user_id)
                .collection("games")
                .where("name", "==", game_name)
                .get()
            )
            if not game_docs:
                print(f"[Meta] Jogo '{game_name}' não encontrado.")
                continue

            game_snapshot = game_docs[0]
            game_data = game_snapshot.to_dict() or {}

            if tipo == "TEMPO":
                target = re.search(r"\d+", str(meta.get("valor_meta") or ""))
                target_hours = int(target.group()) if target else 0
                if target_hours <= 0:
                    print(f"[Meta] Objetivo de horas inválido para '{meta_id}'.")
                    continue

                current_hours = int(game_data.get("horas_jogadas", 0) or 0)
                percentage = min(100, round(current_hours / target_hours * 100, 2))
                MetaModel.update_one_meta(user_id, meta_id, {
                    "progresso_atual": f"{current_hours}h de {target_hours}h",
                    "percentual": percentage,
                    "status": (
                        MetaStatus.concluida.value
                        if current_hours >= target_hours
                        else MetaStatus.em_andamento.value
                    ),
                })
                continue

            if tipo == "CONCLUSAO":
                user_snapshot = db.collection("users").document(user_id).get()
                user_data = user_snapshot.to_dict() or {}
                steam_id = user_data.get("steam_id")
                appid = game_data.get("appid") or game_snapshot.id
                if not steam_id or not appid:
                    print(f"[Meta] Steam ID ou appid ausente para '{meta_id}'.")
                    continue

                obtained = fetch_player_achievements(steam_id, int(appid))
                total = fetch_total_achievements(int(appid))
                percentage = min(100, round(obtained / total * 100, 2)) if total else 0
                status = (
                    MetaStatus.concluida.value
                    if total > 0 and obtained >= total
                    else MetaStatus.em_andamento.value
                )
                MetaModel.update_one_meta(user_id, meta_id, {
                    "progresso_atual": f"{obtained}/{total}",
                    "percentual": percentage,
                    "status": status,
                })
