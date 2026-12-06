import json
import sqlite3

from quizcord.modelos import NovaPergunta, Pergunta, validar_nova_pergunta
from quizcord.placar import config_do_servidor


class JaRespondeu(Exception):
    pass


PERGUNTA_ENCERRADA_PARA_O_JOGADOR = (
    "EXISTS ("
    " SELECT 1 FROM respostas r"
    " WHERE r.pergunta_id = p.id"
    " AND r.guild_id = :guild_id"
    " AND r.usuario_id = :usuario_id"
    " AND r.id > :desde_resposta"
    " AND (r.acertou = 1 OR p.repetir_se_errar = 0)"
    ")"
)


def _linha_para_pergunta(linha: sqlite3.Row) -> Pergunta:
    alternativas_em_json = linha["alternativas"] or "[]"
    aceitas_em_json = linha["respostas_aceitas"] or "[]"
    return Pergunta(
        id=linha["id"],
        enunciado=linha["enunciado"],
        tipo=linha["tipo"],
        alternativas=json.loads(alternativas_em_json),
        resposta_correta=linha["resposta_correta"],
        respostas_aceitas=json.loads(aceitas_em_json),
        pontos=linha["pontos"],
        ativa=bool(linha["ativa"]),
        repetir_se_errar=bool(linha["repetir_se_errar"]),
    )


def criar_pergunta(conexao: sqlite3.Connection, nova: NovaPergunta) -> int:
    validar_nova_pergunta(nova)
    cursor = conexao.execute(
        "INSERT INTO perguntas"
        " (enunciado, tipo, alternativas, resposta_correta, respostas_aceitas, pontos,"
        " repetir_se_errar)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            nova.enunciado.strip(),
            nova.tipo,
            json.dumps(nova.alternativas, ensure_ascii=False),
            nova.resposta_correta,
            json.dumps(nova.respostas_aceitas, ensure_ascii=False),
            nova.pontos,
            int(nova.repetir_se_errar),
        ),
    )
    conexao.commit()
    return cursor.lastrowid


def buscar_pergunta(conexao: sqlite3.Connection, pergunta_id: int) -> Pergunta | None:
    linha = conexao.execute("SELECT * FROM perguntas WHERE id = ?", (pergunta_id,)).fetchone()
    if linha is None:
        return None
    return _linha_para_pergunta(linha)


def listar_perguntas(conexao: sqlite3.Connection) -> list[Pergunta]:
    linhas = conexao.execute("SELECT * FROM perguntas ORDER BY id").fetchall()
    return [_linha_para_pergunta(linha) for linha in linhas]


def definir_se_esta_ativa(conexao: sqlite3.Connection, pergunta_id: int, ativa: bool) -> bool:
    cursor = conexao.execute(
        "UPDATE perguntas SET ativa = ? WHERE id = ?", (int(ativa), pergunta_id)
    )
    conexao.commit()
    return cursor.rowcount > 0


def desativar_pergunta(conexao: sqlite3.Connection, pergunta_id: int) -> bool:
    return definir_se_esta_ativa(conexao, pergunta_id, False)


def _parametros_do_jogador(conexao: sqlite3.Connection, guild_id: str, usuario_id: str) -> dict:
    config = config_do_servidor(conexao, guild_id)
    return {
        "guild_id": guild_id,
        "usuario_id": usuario_id,
        "desde_resposta": config.perguntas_desde_resposta,
    }


def sortear_pergunta_nao_respondida(
    conexao: sqlite3.Connection, guild_id: str, usuario_id: str
) -> Pergunta | None:
    parametros = _parametros_do_jogador(conexao, guild_id, usuario_id)
    linha = conexao.execute(
        f"SELECT * FROM perguntas p WHERE p.ativa = 1 AND NOT {PERGUNTA_ENCERRADA_PARA_O_JOGADOR}"
        " ORDER BY RANDOM() LIMIT 1",
        parametros,
    ).fetchone()
    if linha is None:
        return None
    return _linha_para_pergunta(linha)


def pergunta_encerrada(
    conexao: sqlite3.Connection, pergunta_id: int, guild_id: str, usuario_id: str
) -> bool:
    parametros = _parametros_do_jogador(conexao, guild_id, usuario_id)
    parametros["pergunta_id"] = pergunta_id
    linha = conexao.execute(
        f"SELECT {PERGUNTA_ENCERRADA_PARA_O_JOGADOR} FROM perguntas p WHERE p.id = :pergunta_id",
        parametros,
    ).fetchone()
    return bool(linha[0])


def gravar_resposta(
    conexao: sqlite3.Connection,
    pergunta_id: int,
    guild_id: str,
    usuario_id: str,
    resposta: str,
    acertou: bool,
    pontos: int,
) -> None:
    if pergunta_encerrada(conexao, pergunta_id, guild_id, usuario_id):
        raise JaRespondeu()

    conexao.execute(
        "INSERT INTO respostas"
        " (pergunta_id, guild_id, usuario_id, resposta, acertou, pontos)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (pergunta_id, guild_id, usuario_id, resposta, int(acertou), pontos),
    )
    conexao.commit()
