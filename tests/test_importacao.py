import json

import pytest

from quizcord.importacao import (
    nova_pergunta_do_formulario,
    perguntas_do_json,
    separar_linhas,
)
from quizcord.modelos import PerguntaInvalida


def em_bytes(dados: object) -> bytes:
    return json.dumps(dados).encode("utf-8")


def test_separar_linhas_ignora_vazias_e_espacos():
    assert separar_linhas(" a \n\n  b\n") == ["a", "b"]


def test_formulario_de_botoes_converte_numero_para_indice():
    nova = nova_pergunta_do_formulario("botoes", "Pergunta?", "A\nB\nC", "2", "1")
    assert nova.alternativas == ["A", "B", "C"]
    assert nova.resposta_correta == 1


def test_formulario_de_texto_usa_as_linhas_como_respostas_aceitas():
    nova = nova_pergunta_do_formulario("texto", "Pergunta?", "Paris\nparis", "", "2")
    assert nova.respostas_aceitas == ["Paris", "paris"]
    assert nova.resposta_correta is None
    assert nova.pontos == 2


@pytest.mark.parametrize(
    ("tipo", "linhas", "correta", "pontos"),
    [
        ("botoes", "A\nB", "abc", "1"),
        ("botoes", "A\nB", "3", "1"),
        ("botoes", "A\nB", "0", "1"),
        ("botoes", "A", "1", "1"),
        ("botoes", "A\nB", "1", "muitos"),
        ("texto", "", "", "1"),
    ],
)
def test_formulario_invalido_e_recusado(tipo, linhas, correta, pontos):
    with pytest.raises(PerguntaInvalida):
        nova_pergunta_do_formulario(tipo, "Pergunta?", linhas, correta, pontos)


def test_json_bom_entra_com_os_tres_tipos():
    conteudo = em_bytes(
        [
            {"enunciado": "A?", "alternativas": ["x", "y"], "correta": 0},
            {"enunciado": "B?", "tipo": "lista", "alternativas": ["x", "y"], "correta": 1},
            {"enunciado": "C?", "tipo": "texto", "respostas_aceitas": ["x"], "pontos": 3},
        ]
    )
    perguntas = perguntas_do_json(conteudo)
    assert [pergunta.tipo for pergunta in perguntas] == ["botoes", "lista", "texto"]
    assert perguntas[2].pontos == 3


@pytest.mark.parametrize(
    "conteudo",
    [
        b"isso nao e json",
        em_bytes({"enunciado": "A?"}),
        em_bytes([]),
        em_bytes(["texto solto"]),
        em_bytes([{"alternativas": ["x", "y"], "correta": 0}]),
        em_bytes([{"enunciado": "A?", "alternativas": ["x", "y"], "correta": 5}]),
        em_bytes([{"enunciado": "A?", "alternativas": ["x"], "correta": 0}]),
        em_bytes([{"enunciado": "A?", "alternativas": "xy", "correta": 0}]),
        em_bytes([{"enunciado": "A?", "alternativas": ["x", "y"], "correta": True}]),
        em_bytes([{"enunciado": "A?", "tipo": "texto"}]),
    ],
)
def test_json_ruim_e_recusado(conteudo):
    with pytest.raises(PerguntaInvalida):
        perguntas_do_json(conteudo)


def test_erro_do_json_diz_qual_pergunta_falhou():
    conteudo = em_bytes(
        [
            {"enunciado": "A?", "alternativas": ["x", "y"], "correta": 0},
            {"enunciado": "B?", "alternativas": ["x", "y"], "correta": 9},
        ]
    )
    with pytest.raises(PerguntaInvalida, match="Pergunta 2"):
        perguntas_do_json(conteudo)


def test_formulario_guarda_se_repete_ao_errar():
    nova = nova_pergunta_do_formulario("botoes", "P?", "A\nB", "1", "1", repetir_se_errar=True)
    assert nova.repetir_se_errar


def test_json_aceita_repetir_se_errar():
    conteudo = em_bytes(
        [{"enunciado": "A?", "alternativas": ["x", "y"], "correta": 0, "repetir_se_errar": True}]
    )
    assert perguntas_do_json(conteudo)[0].repetir_se_errar


def test_json_repetir_se_errar_precisa_ser_booleano():
    conteudo = em_bytes(
        [{"enunciado": "A?", "alternativas": ["x", "y"], "correta": 0, "repetir_se_errar": "sim"}]
    )
    with pytest.raises(PerguntaInvalida):
        perguntas_do_json(conteudo)
