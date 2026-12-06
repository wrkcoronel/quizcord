import sqlite3
from pathlib import Path

PASTA_MIGRACOES = Path(__file__).parent / "migrations"


def abrir_conexao(caminho: str) -> sqlite3.Connection:
    if caminho != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)

    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.execute("PRAGMA journal_mode = WAL")
    aplicar_migracoes(conexao)
    return conexao


def aplicar_migracoes(conexao: sqlite3.Connection) -> None:
    versao_atual = conexao.execute("PRAGMA user_version").fetchone()[0]
    arquivos = sorted(PASTA_MIGRACOES.glob("*.sql"))

    for numero, arquivo in enumerate(arquivos, start=1):
        if numero <= versao_atual:
            continue
        conexao.executescript(arquivo.read_text(encoding="utf-8"))
        conexao.execute(f"PRAGMA user_version = {numero}")
        conexao.commit()
