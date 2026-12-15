import requests
import time
import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from app.services import ai_services
from ..config import settings
from ..schemas import game_schema
from ..models import game_model

# Tentativa de import do MetaModel
try:
    from ..models.meta_model import MetaModel
except ImportError:
    class MetaModel:
        @staticmethod
        def update_goals(user_id):
            print(f"Aviso: MetaModel não encontrado. Ignorando update de metas para {user_id}.")


# ===========================================================
# VALIDAÇÃO DO STEAM ID (USADO NO CADASTRO E UPDATE)
# ===========================================================
async def validate_steam_id(steam_id: str):
    """
    Verifica se o Steam ID existe e se o perfil é público.
    Se inválido, lança HTTPException com mensagem clara.
    """
    url = (
        f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
        f"?key={settings.steam_api_key}&steamids={steam_id}"
    )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail="Erro ao comunicar com a Steam") from e

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Erro ao comunicar com a Steam")

    data = response.json()
    players = data.get("response", {}).get("players", [])

    if not players:
        raise HTTPException(status_code=400, detail="Steam ID não encontrado.")

    player = players[0]

    # communityvisibilitystate = 3 → perfil público
    if player.get("communityvisibilitystate") != 3:
        raise HTTPException(
            status_code=400,
            detail="O perfil da Steam precisa estar PÚBLICO para importarmos sua biblioteca."
        )

    return player


# URLs base
STEAM_PLAYER_API_URL = "https://api.steampowered.com"
STEAM_STORE_API_URL = "https://store.steampowered.com/api/appdetails"


class SteamService:
    """Wrapper simples usado no Auth Router."""
    @staticmethod
    def sync_library(user_id: str, steam_id: str):
        return sync_steam_library(user_id, steam_id)


# ===========================================================
# BUSCAR DETALHES DO JOGO NA LOJA STEAM
# ===========================================================
def fetch_game_details_from_store(appid: int) -> dict:
    params = {"appids": appid, "cc": "br", "l": "brazilian"}

    try:
        time.sleep(0.1)
        response = requests.get(STEAM_STORE_API_URL, params=params, timeout=10)

        if response.status_code != 200:
            return {"error": f"HTTP {response.status_code}"}

        data = response.json()
        game_data = data.get(str(appid), {})

        if not game_data.get("success"):
            return {"error": "Jogo não encontrado"}

        return game_data.get("data", {})

    except Exception as e:
        return {"error": f"Erro loja: {e}"}


def enrich_game_with_store_details(game_data: dict, details: dict | None = None) -> dict:
    """Add Steam Store metadata to a game payload before persisting it."""
    enriched = dict(game_data)
    appid = int(enriched["appid"])
    details = details if details is not None else fetch_game_details_from_store(appid)
    if details.get("error"):
        return enriched

    if details.get("name"):
        enriched["name"] = details["name"]
    if details.get("header_image"):
        enriched["img_logo_url"] = details["header_image"]

    enriched["descricao"] = details.get("short_description") or enriched.get("descricao")
    enriched["descricao_completa"] = details.get("detailed_description") or enriched.get("descricao_completa")
    enriched["sobre"] = details.get("about_the_game") or enriched.get("sobre")
    enriched["linguas"] = details.get("supported_languages") or enriched.get("linguas")
    enriched["website"] = details.get("website") or enriched.get("website")
    enriched["controller_support"] = details.get("controller_support") or enriched.get("controller_support")

    pc_requirements = details.get("pc_requirements") or {}
    if isinstance(pc_requirements, dict):
        enriched["requisitos_minimos"] = pc_requirements.get("minimum") or None
        enriched["requisitos_recomendados"] = pc_requirements.get("recommended") or None

    for source_key, minimum_key, recommended_key in (
        ("mac_requirements", "requisitos_mac_minimos", "requisitos_mac_recomendados"),
        ("linux_requirements", "requisitos_linux_minimos", "requisitos_linux_recomendados"),
    ):
        requirements = details.get(source_key) or {}
        if isinstance(requirements, dict):
            enriched[minimum_key] = requirements.get("minimum") or None
            enriched[recommended_key] = requirements.get("recommended") or None

    genres = details.get("genres") or []
    if genres:
        enriched["genero"] = ", ".join(item["description"] for item in genres if item.get("description"))

    developers = details.get("developers") or []
    if developers:
        enriched["desenvolvedor"] = ", ".join(developers)

    publishers = details.get("publishers") or []
    if publishers:
        enriched["publisher"] = ", ".join(publishers)

    categories = details.get("categories") or []
    if categories:
        enriched["categorias"] = ", ".join(item["description"] for item in categories if item.get("description"))

    release_date = details.get("release_date") or {}
    if isinstance(release_date, dict):
        enriched["data_lancamento"] = release_date.get("date") or None

    metacritic = details.get("metacritic") or {}
    if isinstance(metacritic, dict):
        enriched["metacritic"] = metacritic.get("score")

    platforms = details.get("platforms") or {}
    if isinstance(platforms, dict):
        enriched["plataformas"] = [
            platform for platform in ("windows", "mac", "linux")
            if platforms.get(platform)
        ]

    enriched["is_free"] = bool(details.get("is_free", False))
    price = details.get("price_overview") or {}
    if isinstance(price, dict) and price:
        enriched["preco"] = {
            "moeda": price.get("currency"),
            "preco_original": price.get("initial"),
            "preco_final": price.get("final"),
            "desconto_percentual": price.get("discount_percent"),
        }
    elif enriched["is_free"]:
        enriched["preco"] = {
            "moeda": None,
            "preco_original": 0,
            "preco_final": 0,
            "desconto_percentual": 0,
        }

    return enriched


# ===========================================================
# CONQUISTAS — TOTAL E OBTIDAS PELO JOGADOR
# ===========================================================
def fetch_total_achievements(appid: int) -> int:
    url = (
        f"{STEAM_PLAYER_API_URL}/ISteamUserStats/GetSchemaForGame/v2/"
        f"?key={settings.steam_api_key}&appid={appid}"
    )
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            ach = (
                data.get("game", {})
                .get("availableGameStats", {})
                .get("achievements")
            )
            return len(ach) if ach else 0
    except:
        pass
    return 0


def fetch_player_achievements(steam_id: str, appid: int) -> int:
    url = (
        f"{STEAM_PLAYER_API_URL}/ISteamUserStats/GetPlayerAchievements/v1/"
        f"?key={settings.steam_api_key}&steamid={steam_id}&appid={appid}"
    )
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            ach = data.get("playerstats", {}).get("achievements")
            if ach:
                return sum(1 for a in ach if a.get("achieved") == 1)
    except:
        pass
    return 0


# ===========================================================
# SINCRONIZAÇÃO DA BIBLIOTECA
# ===========================================================
def sync_steam_library(user_id: str, steam_id: str) -> list:
    print(f"Iniciando sincronização completa para {user_id}...")

    if not settings.steam_api_key:
        print("ERRO: steam_api_key não encontrada.")
        return []

    url = (
        f"{STEAM_PLAYER_API_URL}/IPlayerService/GetOwnedGames/v1/"
        f"?key={settings.steam_api_key}&steamid={steam_id}&format=json"
        f"&include_appinfo=true&include_played_free_games=true"
    )

    try:
        response = requests.get(url, timeout=15)

        if response.status_code == 403:
            print("Erro 403: SteamID privado ou chave inválida.")
            return []

        response.raise_for_status()
        data = response.json()

        if "response" not in data or "games" not in data["response"]:
            print("Biblioteca vazia ou perfil privado.")
            return []

        steam_games = data["response"]["games"]
        print(f"{len(steam_games)} jogos encontrados. Processando...")

        batch_buffer = []
        BATCH_SIZE = 10

        for game_dict in steam_games:
            if "appid" not in game_dict:
                continue

            appid = int(game_dict["appid"])
            game_dict["appid"] = appid

            # Details from the Steam Store (some fields are optional per game).
            full_details = fetch_game_details_from_store(appid)
            if not full_details.get("error") and full_details.get("type", "").lower() != "game":
                continue
            game_dict = (
                enrich_game_with_store_details(game_dict, full_details)
                if not full_details.get("error")
                else game_dict
            )

            # Status
            if "playtime_forever" in game_dict:
                # Keep fractional hours so short sessions do not become 0h.
                game_dict["horas_jogadas"] = round(max(0, game_dict["playtime_forever"]) / 60, 2)
                game_dict["status"] = (
                    "Iniciado" if game_dict["horas_jogadas"] > 0 else "Não Iniciado"
                )

            # Conquistas
            game_dict["conquistas_totais"] = fetch_total_achievements(appid)
            if game_dict["conquistas_totais"] > 0:
                game_dict["conquistas_obtidas"] = fetch_player_achievements(steam_id, appid)

            # Validação Pydantic
            try:
                game_data = game_schema.GameBase(**game_dict)
                batch_buffer.append(game_data)
            except ValidationError as e:
                print(f"Erro validação jogo {appid}: {e}")

            # Salvar lote
            if len(batch_buffer) >= BATCH_SIZE:
                game_model.sync_steam_games_batch(user_id, batch_buffer)
                batch_buffer = []

        # Último lote
        if batch_buffer:
            game_model.sync_steam_games_batch(user_id, batch_buffer)

        print("Atualizando metas...")
        MetaModel.update_goals(user_id)

        print("Treinando IA...")
        ai_services.train_and_save_model(user_id)

        print("Sincronização concluída.")
        return []

    except Exception as e:
        print(f"Erro fatal na sincronização: {e}")
        return []


# ===========================================================
# PERFIL — Dados públicos do usuário
# ===========================================================
def fetch_steam_user_profile(steam_id: str) -> dict:
    if not settings.steam_api_key:
        return {}

    url = f"{STEAM_PLAYER_API_URL}/ISteamUser/GetPlayerSummaries/v0002/"
    params = {"key": settings.steam_api_key, "steamids": steam_id}

    try:
        r = requests.get(url, params=params, timeout=5)
        r.raise_for_status()
        data = r.json()

        players = data.get("response", {}).get("players", [])
        if not players:
            return {}

        p = players[0]

        return {
            "personaname": p.get("personaname"),
            "realname": p.get("realname"),
            "avatar": p.get("avatarfull"),
            "profileurl": p.get("profileurl"),
            "loccountrycode": p.get("loccountrycode"),
        }

    except Exception:
        return {}


__all__ = [
    "sync_steam_library",
    "fetch_steam_user_profile",
    "validate_steam_id",
    "SteamService"
]
