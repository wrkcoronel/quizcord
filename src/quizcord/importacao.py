import json

from quizcord.modelos import NovaPergunta, PerguntaInvalida, validar_nova_pergunta
from quizcord.pontuacao import TIPO_BOTOES, TIPO_TEXTO

LIMITE_DE_PERGUNTAS = 500


def separar_linhas(texto: str) -> list[str]:
    linhas = [linha.strip() for linha in texto.splitlines()]
    return [linha for linha in linhas if linha]


def _inteiro(texto: str, nome_do_campo: str) -> int:
    try:
        return int(texto.strip())
    except ValueError:
        raise PerguntaInvalida(f"{nome_do_campo} precisa ser um número inteiro") from None


def nova_pergunta_do_formulario(
    tipo: str,
    enunciado: str,
    linhas_em_texto: str,
    numero_da_correta: str,
    pontos: str,
    repetir_se_errar: bool = False,
) -> NovaPergunta:
    linhas = separar_linhas(linhas_em_texto)
    quantidade_de_pontos = _inteiro(pontos, "Os pontos")

    if tipo == TIPO_TEXTO:
        nova = NovaPergunta(
            enunciado=enunciado,
            tipo=tipo,
            alternativas=[],
            resposta_correta=None,
            respostas_aceitas=linhas,
            pontos=quantidade_de_pontos,
            repetir_se_errar=repetir_se_errar,
        )
    else:
        posicao_da_correta = _inteiro(numero_da_correta, "O número da alternativa certa")
        nova = NovaPergunta(
            enunciado=enunciado,
            tipo=tipo,
            alternativas=linhas,
            resposta_correta=posicao_da_correta - 1,
            respostas_aceitas=[],
            pontos=quantidade_de_pontos,
            repetir_se_errar=repetir_se_errar,
        )

    validar_nova_pergunta(nova)
    return nova


def perguntas_do_json(conteudo: bytes) -> list[NovaPergunta]:
    try:
        dados = json.loads(conteudo.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PerguntaInvalida("O arquivo não é um JSON válido") from None

    if not isinstance(dados, list) or not dados:
        raise PerguntaInvalida("O JSON precisa ser uma lista com pelo menos uma pergunta")

    if len(dados) > LIMITE_DE_PERGUNTAS:
        raise PerguntaInvalida(f"O limite é de {LIMITE_DE_PERGUNTAS} perguntas por arquivo")

    perguntas = []
    for posicao, item in enumerate(dados, start=1):
        try:
            perguntas.append(_pergunta_do_item(item))
        except PerguntaInvalida as erro:
            raise PerguntaInvalida(f"Pergunta {posicao}: {erro}") from None
    return perguntas


def _pergunta_do_item(item: object) -> NovaPergunta:
    if not isinstance(item, dict):
        raise PerguntaInvalida("cada pergunta precisa ser um objeto")

    enunciado = item.get("enunciado")
    if not isinstance(enunciado, str):
        raise PerguntaInvalida("falta o enunciado")

    pontos = _inteiro_opcional(item.get("pontos", 1), "pontos")
    if pontos is None:
        raise PerguntaInvalida("pontos precisa ser um número inteiro")

    repetir_se_errar = item.get("repetir_se_errar", False)
    if not isinstance(repetir_se_errar, bool):
        raise PerguntaInvalida("repetir_se_errar precisa ser true ou false")

    nova = NovaPergunta(
        enunciado=enunciado,
        tipo=item.get("tipo", TIPO_BOTOES),
        alternativas=_lista_de_textos(item.get("alternativas", []), "alternativas"),
        resposta_correta=_inteiro_opcional(item.get("correta"), "correta"),
        respostas_aceitas=_lista_de_textos(item.get("respostas_aceitas", []), "respostas_aceitas"),
        pontos=pontos,
        repetir_se_errar=repetir_se_errar,
    )
    validar_nova_pergunta(nova)
    return nova


def _lista_de_textos(valor: object, nome_do_campo: str) -> list[str]:
    if not isinstance(valor, list) or not all(isinstance(texto, str) for texto in valor):
        raise PerguntaInvalida(f"{nome_do_campo} precisa ser uma lista de textos")
    return valor


def _inteiro_opcional(valor: object, nome_do_campo: str) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise PerguntaInvalida(f"{nome_do_campo} precisa ser um número inteiro")
    return valor
