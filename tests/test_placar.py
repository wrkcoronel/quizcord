import pytest

from quizcord import placar, repositorio
from quizcord.db import abrir_conexao
from quizcord.modelos import NovaPergunta

SERVIDOR = "100"
ADMIN = "999"


@pytest.fixture
def conexao():
    conexao_em_memoria = abrir_conexao(":memory:")
    yield conexao_em_memoria
    conexao_em_memoria.close()


def nova_pergunta(conexao, enunciado: str = "A?") -> int:
    pergunta = NovaPergunta(enunciado, "botoes", ["x", "y"], 0, [])
    return repositorio.criar_pergunta(conexao, pergunta)


def responder(conexao, pergunta_id, usuario, pontos, servidor=SERVIDOR):
    acertou = pontos > 0
    repositorio.gravar_resposta(conexao, pergunta_id, servidor, usuario, "x", acertou, pontos)


def test_pontos_somam_so_do_usuario_e_do_servidor(conexao):
    primeira = nova_pergunta(conexao, "A")
    segunda = nova_pergunta(conexao, "B")
    responder(conexao, primeira, "1", 2)
    responder(conexao, segunda, "1", 0)
    responder(conexao, primeira, "2", 2)
    responder(conexao, primeira, "1", 2, servidor="outro")

    assert placar.somar_pontos(conexao, SERVIDOR, "1") == 2
    assert placar.somar_pontos(conexao, SERVIDOR, "999") == 0


def test_ranking_ordena_e_desempata_sempre_igual(conexao):
    primeira = nova_pergunta(conexao, "A")
    segunda = nova_pergunta(conexao, "B")
    responder(conexao, primeira, "ana", 1)
    responder(conexao, primeira, "bia", 1)
    responder(conexao, segunda, "caio", 5)

    ranking = placar.montar_ranking(conexao, SERVIDOR)

    assert [linha.usuario_id for linha in ranking] == ["caio", "ana", "bia"]
    assert [linha.pontos for linha in ranking] == [5, 1, 1]


def test_ajuste_soma_e_pode_deixar_negativo(conexao):
    pergunta_id = nova_pergunta(conexao)
    responder(conexao, pergunta_id, "1", 3)

    placar.ajustar_pontos(conexao, SERVIDOR, "1", 2, "bônus", ADMIN)
    assert placar.somar_pontos(conexao, SERVIDOR, "1") == 5

    placar.ajustar_pontos(conexao, SERVIDOR, "1", -10, "punição", ADMIN)
    assert placar.somar_pontos(conexao, SERVIDOR, "1") == -5


def test_ajuste_aparece_no_ranking(conexao):
    placar.ajustar_pontos(conexao, SERVIDOR, "novato", 7, "bônus", ADMIN)
    ranking = placar.montar_ranking(conexao, SERVIDOR)
    assert ranking[0].usuario_id == "novato"
    assert ranking[0].pontos == 7


def test_definir_deixa_o_total_exato(conexao):
    pergunta_id = nova_pergunta(conexao)
    responder(conexao, pergunta_id, "1", 3)

    diferenca = placar.definir_pontos(conexao, SERVIDOR, "1", 50, ADMIN)

    assert diferenca == 47
    assert placar.somar_pontos(conexao, SERVIDOR, "1") == 50


def test_definir_todos_muda_quem_jogou_na_temporada(conexao):
    pergunta_id = nova_pergunta(conexao)
    responder(conexao, pergunta_id, "ana", 1)
    responder(conexao, pergunta_id, "bia", 0)
    placar.ajustar_pontos(conexao, SERVIDOR, "caio", 9, "bônus", ADMIN)

    quantidade = placar.definir_pontos_de_todos(conexao, SERVIDOR, 10, ADMIN)

    assert quantidade == 3
    for usuario in ("ana", "bia", "caio"):
        assert placar.somar_pontos(conexao, SERVIDOR, usuario) == 10


def test_zerar_limpa_pontos_e_ranking_sem_apagar_historico(conexao):
    pergunta_id = nova_pergunta(conexao)
    responder(conexao, pergunta_id, "1", 3)
    placar.ajustar_pontos(conexao, SERVIDOR, "1", 4, "bônus", ADMIN)

    placar.zerar_pontos(conexao, SERVIDOR, liberar_perguntas=False)

    assert placar.somar_pontos(conexao, SERVIDOR, "1") == 0
    assert placar.montar_ranking(conexao, SERVIDOR) == []
    total_de_respostas = conexao.execute("SELECT COUNT(*) FROM respostas").fetchone()[0]
    assert total_de_respostas == 1


def test_zerar_um_servidor_nao_mexe_no_outro(conexao):
    pergunta_id = nova_pergunta(conexao)
    responder(conexao, pergunta_id, "1", 3, servidor="outro")

    placar.zerar_pontos(conexao, SERVIDOR, liberar_perguntas=True)

    assert placar.somar_pontos(conexao, "outro", "1") == 3


def test_pontos_depois_de_zerar_contam_normalmente(conexao):
    pergunta_id = nova_pergunta(conexao)
    placar.zerar_pontos(conexao, SERVIDOR, liberar_perguntas=False)
    responder(conexao, pergunta_id, "1", 2)
    placar.ajustar_pontos(conexao, SERVIDOR, "1", 1, "bônus", ADMIN)

    assert placar.somar_pontos(conexao, SERVIDOR, "1") == 3


def test_limite_comeca_vazio_e_pode_ser_tirado(conexao):
    assert placar.config_do_servidor(conexao, SERVIDOR).limite_de_pontos is None

    placar.definir_limite(conexao, SERVIDOR, 100)
    assert placar.config_do_servidor(conexao, SERVIDOR).limite_de_pontos == 100

    placar.definir_limite(conexao, SERVIDOR, None)
    assert placar.config_do_servidor(conexao, SERVIDOR).limite_de_pontos is None
