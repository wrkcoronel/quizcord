import pytest

from quizcord import placar, repositorio
from quizcord.db import abrir_conexao
from quizcord.modelos import NovaPergunta, PerguntaInvalida
from quizcord.repositorio import JaRespondeu

SERVIDOR = "100"


@pytest.fixture
def conexao():
    conexao_em_memoria = abrir_conexao(":memory:")
    yield conexao_em_memoria
    conexao_em_memoria.close()


def pergunta_de_botoes(enunciado: str = "Capital da França?", repetir: bool = False):
    return NovaPergunta(
        enunciado=enunciado,
        tipo="botoes",
        alternativas=["Paris", "Roma", "Lima"],
        resposta_correta=0,
        respostas_aceitas=[],
        repetir_se_errar=repetir,
    )


def pergunta_de_texto() -> NovaPergunta:
    return NovaPergunta(
        enunciado="Quem pintou a Mona Lisa?",
        tipo="texto",
        alternativas=[],
        resposta_correta=None,
        respostas_aceitas=["Leonardo da Vinci", "da Vinci"],
    )


def responder(conexao, pergunta_id, usuario="1", acertou=True, pontos=1):
    repositorio.gravar_resposta(
        conexao, pergunta_id, SERVIDOR, usuario, "resposta", acertou, pontos
    )


def test_migracao_define_a_versao_do_banco(conexao):
    versao = conexao.execute("PRAGMA user_version").fetchone()[0]
    assert versao == 1


def test_cria_e_busca_os_tres_tipos(conexao):
    id_botoes = repositorio.criar_pergunta(conexao, pergunta_de_botoes(repetir=True))
    id_lista = repositorio.criar_pergunta(
        conexao,
        NovaPergunta("Cor do céu?", "lista", ["Azul", "Verde"], 0, []),
    )
    id_texto = repositorio.criar_pergunta(conexao, pergunta_de_texto())

    botoes = repositorio.buscar_pergunta(conexao, id_botoes)
    assert botoes.tipo == "botoes"
    assert botoes.repetir_se_errar
    assert repositorio.buscar_pergunta(conexao, id_lista).alternativas == ["Azul", "Verde"]
    assert not repositorio.buscar_pergunta(conexao, id_lista).repetir_se_errar
    assert repositorio.buscar_pergunta(conexao, id_texto).respostas_aceitas == [
        "Leonardo da Vinci",
        "da Vinci",
    ]


@pytest.mark.parametrize(
    "pergunta",
    [
        NovaPergunta("", "botoes", ["a", "b"], 0, []),
        NovaPergunta("x", "botoes", ["a"], 0, []),
        NovaPergunta("x", "botoes", ["a", "b", "c", "d", "e", "f"], 0, []),
        NovaPergunta("x", "botoes", ["a", "b"], 2, []),
        NovaPergunta("x", "lista", ["a", "b"], None, []),
        NovaPergunta("x", "texto", [], None, []),
        NovaPergunta("x", "texto", [], None, ["  "]),
        NovaPergunta("x", "desconhecido", [], None, []),
        NovaPergunta("x", "botoes", ["a", "b"], 0, [], pontos=0),
    ],
)
def test_pergunta_invalida_e_recusada(conexao, pergunta):
    with pytest.raises(PerguntaInvalida):
        repositorio.criar_pergunta(conexao, pergunta)


def test_lista_aceita_ate_25_alternativas(conexao):
    alternativas = [f"opção {numero}" for numero in range(25)]
    repositorio.criar_pergunta(conexao, NovaPergunta("x", "lista", alternativas, 24, []))


def test_acertou_nao_responde_de_novo(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes(repetir=True))
    responder(conexao, pergunta_id, acertou=True)

    with pytest.raises(JaRespondeu):
        responder(conexao, pergunta_id, acertou=True)


def test_errou_em_pergunta_que_acaba_nao_responde_de_novo(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes(repetir=False))
    responder(conexao, pergunta_id, acertou=False, pontos=0)

    with pytest.raises(JaRespondeu):
        responder(conexao, pergunta_id, acertou=True)
    assert repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1") is None


def test_errou_em_pergunta_que_repete_pode_tentar_ate_acertar(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes(repetir=True))
    responder(conexao, pergunta_id, acertou=False, pontos=0)
    responder(conexao, pergunta_id, acertou=False, pontos=0)

    sorteada = repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1")
    assert sorteada.id == pergunta_id

    responder(conexao, pergunta_id, acertou=True)
    assert repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1") is None


def test_sorteio_ignora_inativa_e_ja_respondida(conexao):
    respondida = repositorio.criar_pergunta(conexao, pergunta_de_botoes("A"))
    inativa = repositorio.criar_pergunta(conexao, pergunta_de_botoes("B"))
    livre = repositorio.criar_pergunta(conexao, pergunta_de_botoes("C"))
    responder(conexao, respondida)
    repositorio.desativar_pergunta(conexao, inativa)

    for _ in range(20):
        sorteada = repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1")
        assert sorteada.id == livre


def test_resposta_vale_so_para_o_proprio_servidor(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes())
    repositorio.gravar_resposta(conexao, pergunta_id, "outro", "1", "x", True, 1)

    sorteada = repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1")
    assert sorteada.id == pergunta_id


def test_zerar_sem_liberar_mantem_perguntas_encerradas(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes())
    responder(conexao, pergunta_id)
    placar.zerar_pontos(conexao, SERVIDOR, liberar_perguntas=False)

    assert repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1") is None


def test_zerar_liberando_devolve_as_perguntas(conexao):
    pergunta_id = repositorio.criar_pergunta(conexao, pergunta_de_botoes())
    responder(conexao, pergunta_id)
    placar.zerar_pontos(conexao, SERVIDOR, liberar_perguntas=True)

    sorteada = repositorio.sortear_pergunta_nao_respondida(conexao, SERVIDOR, "1")
    assert sorteada.id == pergunta_id
    responder(conexao, pergunta_id)
