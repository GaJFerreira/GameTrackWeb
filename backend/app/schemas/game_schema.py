from pydantic import BaseModel
from pydantic import ConfigDict
from typing import Optional, Dict, Any, Union, List
from enum import Enum

class GameStatus(str, Enum):    
    nao_iniciado = "Não Iniciado"
    nao_tenho_interesse = "Não Tenho Interesse"
    quero_jogar = "Quero Jogar"
    iniciado = "Iniciado"
    jogando = "Jogando"
    finalizado = "Finalizado"
    pausado = "Pausado"
    abandonado = "Abandonado"

class InteresseNivel(str, Enum):
    na = "N/A"
    alto = "Alto"
    medio = "Médio"
    baixo = "Baixo"

class TipoCadastro(str, Enum):
    manual = "Manual"
    steam = "Steam"

class precoDetalhes(BaseModel):
    moeda: Optional[str] = None
    preco_original: Optional[int] = None
    preco_final: Optional[int] = None
    desconto_percentual: Optional[int] = None

class requisitosMinimos(BaseModel):
    os: Optional[str] = None
    processador: Optional[str] = None
    memoria: Optional[str] = None
    placa_de_video: Optional[str] = None
    directx: Optional[str] = None
    rede: Optional[str] = None
    armazenamento: Optional[str] = None
    outras_observacoes: Optional[str] = None

class requisitosRecomendados(BaseModel):
    os: Optional[str] = None
    processador: Optional[str] = None
    memoria: Optional[str] = None
    placa_de_video: Optional[str] = None
    directx: Optional[str] = None
    rede: Optional[str] = None
    armazenamento: Optional[str] = None
    outras_observacoes: Optional[str] = None

class GameBase(BaseModel):
    appid: int
    name: str
    playtime_forever: int = 0
    img_icon_url: Optional[str] = None
    img_logo_url: Optional[str] = None

    data_compra: Optional[str] = None
    tipo_cadastro: TipoCadastro = TipoCadastro.steam
    interesse: Optional[str] = "N/A"
    status: GameStatus = GameStatus.nao_iniciado
    nota_pessoal: Optional[int] = 0
    horas_jogadas: float = 0

    conquistas_totais: int = 0
    conquistas_obtidas: int = 0

    genero: Optional[str] = None
    desenvolvedor: Optional[str] = None
    publisher: Optional[str] = None
    descricao: Optional[str] = None
    descricao_completa: Optional[str] = None
    sobre: Optional[str] = None
    linguas: Optional[str] = None

    requisitos_minimos: Optional[Union[requisitosMinimos, Dict[str, Any], str]] = None
    requisitos_recomendados: Optional[Union[requisitosRecomendados, Dict[str, Any], str]] = None
    requisitos_mac_minimos: Optional[str] = None
    requisitos_mac_recomendados: Optional[str] = None
    requisitos_linux_minimos: Optional[str] = None
    requisitos_linux_recomendados: Optional[str] = None

    preco: Optional[precoDetalhes] = None
    is_free: Optional[bool] = None
    plataformas: Optional[List[str]] = None
    website: Optional[str] = None
    controller_support: Optional[str] = None

    categorias: Optional[str] = None
    data_lancamento: Optional[str] = None
    metacritic: Optional[int] = None

    model_config = ConfigDict(
        use_enum_values=True,
        extra="ignore"
    )

class GameCreate(GameBase):
    # A manual add can provide only appid; the Steam Store lookup supplies name.
    name: Optional[str] = None


class GameUpdate(BaseModel):
    interesse: Optional[InteresseNivel] = None
    status: Optional[GameStatus] = None
    nota_pessoal: Optional[int] = None

class Game(GameBase):
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )
