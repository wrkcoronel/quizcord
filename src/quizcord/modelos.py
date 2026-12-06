from dataclasses import dataclass

from quizcord.pontuacao import (
    MAXIMO_BOTOES,
    MAXIMO_LISTA,
    MINIMO_ALTERNATIVAS,
    TIPO_BOTOES,
    TIPO_TEXTO,
    TIPOS_COM_ALTERNATIVAS,
)


class PerguntaInvalida(Exception):
    pass


@dataclass(frozen=True)
class Pergunta:
    id: int
    enunciado: str
    tipo: str
    alternativas: list[str]
    resposta_correta: int | None
    respostas_aceitas: list[str]
    pontos: int
    ativa: bool
    repetir_se_errar: bool = False


@dataclass(frozen=True)
class NovaPergunta:
    enunciado: str
    tipo: str
    alternativas: list[str]
    resposta_correta: int | None
    respostas_aceitas: list[str]
    pontos: int = 1
    repetir_se_errar: bool = False


def validar_nova_pergunta(pergunta: NovaPergunta) -> None:
    if not pergunta.enunciado.strip():
        raise PerguntaInvalida("O enunciado não pode ser vazio")

    if pergunta.pontos < 1:
        raise PerguntaInvalida("Os pontos precisam ser pelo menos 1")

    if pergunta.tipo in TIPOS_COM_ALTERNATIVAS:
        _validar_alternativas(pergunta)
        return

    if pergunta.tipo == TIPO_TEXTO:
        _validar_respostas_aceitas(pergunta)
        return

    raise PerguntaInvalida(f"Tipo desconhecido: {pergunta.tipo}")


def _validar_alternativas(pergunta: NovaPergunta) -> None:
    maximo = MAXIMO_BOTOES if pergunta.tipo == TIPO_BOTOES else MAXIMO_LISTA
    quantidade = len(pergunta.alternativas)

    if quantidade < MINIMO_ALTERNATIVAS or quantidade > maximo:
        raise PerguntaInvalida(
            f"O tipo {pergunta.tipo} precisa de {MINIMO_ALTERNATIVAS} a {maximo} alternativas"
        )

    if any(not alternativa.strip() for alternativa in pergunta.alternativas):
        raise PerguntaInvalida("Nenhuma alternativa pode ser vazia")

    indice = pergunta.resposta_correta
    if indice is None or indice < 0 or indice >= quantidade:
        raise PerguntaInvalida("A resposta correta precisa ser uma posição da lista")


def _validar_respostas_aceitas(pergunta: NovaPergunta) -> None:
    if not pergunta.respostas_aceitas:
        raise PerguntaInvalida("A pergunta de texto precisa de pelo menos uma resposta aceita")

    if any(not resposta.strip() for resposta in pergunta.respostas_aceitas):
        raise PerguntaInvalida("Nenhuma resposta aceita pode ser vazia")
