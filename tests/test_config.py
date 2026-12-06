import pytest

from quizcord import config as modulo_config
from quizcord.config import ErroDeConfiguracao, carregar_config


@pytest.fixture(autouse=True)
def sem_arquivo_env(monkeypatch):
    monkeypatch.setattr(modulo_config, "load_dotenv", lambda: None)
    for nome in ("DISCORD_TOKEN", "DATABASE_PATH", "ADMIN_ROLE_ID", "DEV_GUILD_ID"):
        monkeypatch.delenv(nome, raising=False)


def test_sem_token_da_erro():
    with pytest.raises(ErroDeConfiguracao):
        carregar_config()


def test_valores_padrao(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "abc")
    config = carregar_config()
    assert config.discord_token == "abc"
    assert config.database_path == "data/quizcord.db"
    assert config.admin_role_id is None
    assert config.dev_guild_id is None


def test_ids_opcionais_viram_inteiro(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "abc")
    monkeypatch.setenv("DEV_GUILD_ID", "123")
    assert carregar_config().dev_guild_id == 123


def test_id_invalido_da_erro(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "abc")
    monkeypatch.setenv("ADMIN_ROLE_ID", "não-é-número")
    with pytest.raises(ErroDeConfiguracao):
        carregar_config()
