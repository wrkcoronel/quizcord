import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigDoServidor:
    pontos_desde_resposta: int
    pontos_desde_ajuste: int
    perguntas_desde_resposta: int
    limite_de_pontos: int | None


@dataclass(frozen=True)
class LinhaDoRanking:
    usuario_id: str
    pontos: int


CONSULTA_DOS_MOVIMENTOS = (
    "SELECT usuario_id, pontos, respondido_em AS momento FROM respostas"
    " WHERE guild_id = :guild_id AND id > :desde_resposta"
    " UNION ALL"
    " SELECT usuario_id, pontos, criado_em AS momento FROM ajustes"
    " WHERE guild_id = :guild_id AND id > :desde_ajuste"
)


def config_do_servidor(conexao: sqlite3.Connection, guild_id: str) -> ConfigDoServidor:
    conexao.execute("INSERT OR IGNORE INTO servidores (guild_id) VALUES (?)", (guild_id,))
    conexao.commit()
    linha = conexao.execute("SELECT * FROM servidores WHERE guild_id = ?", (guild_id,)).fetchone()
    return ConfigDoServidor(
        pontos_desde_resposta=linha["pontos_desde_resposta"],
        pontos_desde_ajuste=linha["pontos_desde_ajuste"],
        perguntas_desde_resposta=linha["perguntas_desde_resposta"],
        limite_de_pontos=linha["limite_de_pontos"],
    )


def _parametros_dos_movimentos(conexao: sqlite3.Connection, guild_id: str) -> dict:
    config = config_do_servidor(conexao, guild_id)
    return {
        "guild_id": guild_id,
        "desde_resposta": config.pontos_desde_resposta,
        "desde_ajuste": config.pontos_desde_ajuste,
    }


def somar_pontos(conexao: sqlite3.Connection, guild_id: str, usuario_id: str) -> int:
    parametros = _parametros_dos_movimentos(conexao, guild_id)
    parametros["usuario_id"] = usuario_id
    linha = conexao.execute(
        f"SELECT COALESCE(SUM(pontos), 0) FROM ({CONSULTA_DOS_MOVIMENTOS})"
        " WHERE usuario_id = :usuario_id",
        parametros,
    ).fetchone()
    return linha[0]


def montar_ranking(
    conexao: sqlite3.Connection, guild_id: str, tamanho: int = 10
) -> list[LinhaDoRanking]:
    parametros = _parametros_dos_movimentos(conexao, guild_id)
    parametros["tamanho"] = tamanho
    linhas = conexao.execute(
        f"SELECT usuario_id, SUM(pontos) AS total, MAX(momento) AS ultimo_momento"
        f" FROM ({CONSULTA_DOS_MOVIMENTOS})"
        " GROUP BY usuario_id"
        " ORDER BY total DESC, ultimo_momento ASC, usuario_id ASC"
        " LIMIT :tamanho",
        parametros,
    ).fetchall()
    return [
        LinhaDoRanking(usuario_id=linha["usuario_id"], pontos=linha["total"]) for linha in linhas
    ]


def jogadores_da_temporada(conexao: sqlite3.Connection, guild_id: str) -> list[str]:
    parametros = _parametros_dos_movimentos(conexao, guild_id)
    linhas = conexao.execute(
        f"SELECT DISTINCT usuario_id FROM ({CONSULTA_DOS_MOVIMENTOS}) ORDER BY usuario_id",
        parametros,
    ).fetchall()
    return [linha["usuario_id"] for linha in linhas]


def ajustar_pontos(
    conexao: sqlite3.Connection,
    guild_id: str,
    usuario_id: str,
    pontos: int,
    motivo: str,
    admin_id: str,
) -> None:
    conexao.execute(
        "INSERT INTO ajustes (guild_id, usuario_id, pontos, motivo, admin_id)"
        " VALUES (?, ?, ?, ?, ?)",
        (guild_id, usuario_id, pontos, motivo, admin_id),
    )
    conexao.commit()


def definir_pontos(
    conexao: sqlite3.Connection,
    guild_id: str,
    usuario_id: str,
    pontos_desejados: int,
    admin_id: str,
) -> int:
    total_atual = somar_pontos(conexao, guild_id, usuario_id)
    diferenca = pontos_desejados - total_atual
    if diferenca != 0:
        motivo = f"definido em {pontos_desejados}"
        ajustar_pontos(conexao, guild_id, usuario_id, diferenca, motivo, admin_id)
    return diferenca


def definir_pontos_de_todos(
    conexao: sqlite3.Connection, guild_id: str, pontos_desejados: int, admin_id: str
) -> int:
    jogadores = jogadores_da_temporada(conexao, guild_id)
    for usuario_id in jogadores:
        definir_pontos(conexao, guild_id, usuario_id, pontos_desejados, admin_id)
    return len(jogadores)


def _maior_id(conexao: sqlite3.Connection, tabela: str) -> int:
    return conexao.execute(f"SELECT COALESCE(MAX(id), 0) FROM {tabela}").fetchone()[0]


def zerar_pontos(conexao: sqlite3.Connection, guild_id: str, liberar_perguntas: bool) -> None:
    config_do_servidor(conexao, guild_id)
    ultima_resposta = _maior_id(conexao, "respostas")
    ultimo_ajuste = _maior_id(conexao, "ajustes")

    conexao.execute(
        "UPDATE servidores SET pontos_desde_resposta = ?, pontos_desde_ajuste = ?"
        " WHERE guild_id = ?",
        (ultima_resposta, ultimo_ajuste, guild_id),
    )
    if liberar_perguntas:
        conexao.execute(
            "UPDATE servidores SET perguntas_desde_resposta = ? WHERE guild_id = ?",
            (ultima_resposta, guild_id),
        )
    conexao.commit()


def definir_limite(
    conexao: sqlite3.Connection, guild_id: str, limite_de_pontos: int | None
) -> None:
    config_do_servidor(conexao, guild_id)
    conexao.execute(
        "UPDATE servidores SET limite_de_pontos = ? WHERE guild_id = ?",
        (limite_de_pontos, guild_id),
    )
    conexao.commit()
