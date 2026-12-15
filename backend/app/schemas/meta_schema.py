import re
import unicodedata
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MetaTipo(str, Enum):
    tempo = "TEMPO"
    conclusao = "CONCLUSAO"


class MetaStatus(str, Enum):
    em_andamento = "EM_ANDAMENTO"
    concluida = "CONCLUIDA"
    expirada = "EXPIRADA"


def normalize_meta_type(value: Any) -> str:
    """Normalize current and legacy UI labels to the API enum values."""
    if value is None:
        return MetaTipo.conclusao.value

    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    normalized = text.strip().upper()
    aliases = {
        "TEMPO": MetaTipo.tempo.value,
        "CONCLUSAO": MetaTipo.conclusao.value,
    }
    return aliases.get(normalized, normalized)


class MetaCreate(BaseModel):
    game_name: str = Field(min_length=1)
    tipo: MetaTipo = MetaTipo.conclusao
    valor_meta: str = Field(min_length=1)
    data_limite: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_frontend_fields(cls, value):
        if not isinstance(value, dict):
            return value

        data = dict(value)
        aliases = {
            "game": "game_name",
            "type": "tipo",
            "target": "valor_meta",
            "deadline": "data_limite",
        }
        for old_name, new_name in aliases.items():
            if new_name not in data and old_name in data:
                data[new_name] = data[old_name]

        if "tipo" in data:
            data["tipo"] = normalize_meta_type(data["tipo"])
        return data

    @field_validator("game_name", "valor_meta")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Este campo não pode ficar vazio.")
        return value

    @model_validator(mode="after")
    def validate_time_goal(self):
        if self.tipo == MetaTipo.tempo:
            match = re.search(r"\d+", self.valor_meta)
            if not match or int(match.group()) <= 0:
                raise ValueError("Meta de tempo precisa ter um alvo em horas maior que zero.")
        return self


class MetaUpdate(BaseModel):
    progresso_atual: Optional[str] = None
    percentual: Optional[float] = Field(default=None, ge=0, le=100)
    status: Optional[MetaStatus] = None


class Meta(MetaCreate):
    id: str
    progresso_atual: str = "0"
    percentual: float = Field(default=0, ge=0, le=100)
    status: MetaStatus = MetaStatus.em_andamento

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)
