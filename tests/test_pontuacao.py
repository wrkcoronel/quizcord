from quizcord.pontuacao import (
    chegou_no_limite,
    conferir_alternativa,
    conferir_texto,
    normalizar_texto,
    pontos_ganhos,
)


def test_acerto_soma_os_pontos_da_pergunta():
    assert pontos_ganhos(acertou=True, pontos_da_pergunta=3) == 3


def test_erro_nao_soma_pontos():
    assert pontos_ganhos(acertou=False, pontos_da_pergunta=3) == 0


def test_alternativa_certa_e_errada():
    assert conferir_alternativa(indice_escolhido=1, indice_correto=1)
    assert not conferir_alternativa(indice_escolhido=0, indice_correto=1)


def test_normalizar_tira_acento_espaco_e_maiuscula():
    assert normalizar_texto("  São   PAULO ") == "sao paulo"


def test_texto_aceita_variacoes_de_escrita():
    aceitas = ["Leonardo da Vinci", "da Vinci"]
    assert conferir_texto("  LEONARDO  DA VINCI", aceitas)
    assert conferir_texto("da vinci", aceitas)


def test_texto_errado_e_recusado():
    assert not conferir_texto("Michelangelo", ["Leonardo da Vinci"])


def test_limite_corta_o_que_passa_do_teto():
    assert pontos_ganhos(True, 5, total_atual=8, limite_de_pontos=10) == 2


def test_limite_atingido_nao_ganha_mais():
    assert pontos_ganhos(True, 5, total_atual=10, limite_de_pontos=10) == 0


def test_sem_limite_ganha_tudo():
    assert pontos_ganhos(True, 5, total_atual=1000, limite_de_pontos=None) == 5


def test_negativo_continua_ganhando_com_limite():
    assert pontos_ganhos(True, 3, total_atual=-4, limite_de_pontos=10) == 3


def test_chegou_no_limite():
    assert chegou_no_limite(10, 10)
    assert chegou_no_limite(12, 10)
    assert not chegou_no_limite(9, 10)
    assert not chegou_no_limite(1000, None)
