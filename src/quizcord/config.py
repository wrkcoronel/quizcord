import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ErroDeConfiguracao(Exception):
    pass


@dataclass(frozen=True)
class Config:
    discord_token: str
    database_path: str
    admin_role_id: int | None
    dev_guild_id: int | None


def _inteiro_opcional(nome: str) -> int | None:
    valor = os.environ.get(nome, "").strip()
    if not valor:
        return None
    try:
        return int(valor)
    except ValueError:
        raise ErroDeConfiguracao(f"{nome} precisa ser um número inteiro") from None


def carregar_config() -> Config:
    load_dotenv()

    token = os.environ.get("DISCORD_TOKEN", "").strip()
    if not token:
        raise ErroDeConfiguracao("DISCORD_TOKEN não está definido (veja o .env.example)")

    return Config(
        discord_token=token,
        database_path=os.environ.get("DATABASE_PATH", "data/quizcord.db"),
        admin_role_id=_inteiro_opcional("ADMIN_ROLE_ID"),
        dev_guild_id=_inteiro_opcional("DEV_GUILD_ID"),
    )
