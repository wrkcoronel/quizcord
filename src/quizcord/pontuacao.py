import unicodedata

TIPO_BOTOES = "botoes"
TIPO_LISTA = "lista"
TIPO_TEXTO = "texto"

TIPOS_COM_ALTERNATIVAS = (TIPO_BOTOES, TIPO_LISTA)

MINIMO_ALTERNATIVAS = 2
MAXIMO_BOTOES = 5
MAXIMO_LISTA = 25


def normalizar_texto(texto: str) -> str:
    sem_espacos_nas_pontas = texto.strip().lower()
    decomposto = unicodedata.normalize("NFKD", sem_espacos_nas_pontas)
    sem_acentos = "".join(letra for letra in decomposto if not unicodedata.combining(letra))
    return " ".join(sem_acentos.split())


def conferir_alternativa(indice_escolhido: int, indice_correto: int) -> bool:
    return indice_escolhido == indice_correto


def conferir_texto(texto_digitado: str, respostas_aceitas: list[str]) -> bool:
    digitado = normalizar_texto(texto_digitado)
    aceitas = [normalizar_texto(resposta) for resposta in respostas_aceitas]
    return digitado in aceitas


def pontos_ganhos(
    acertou: bool,
    pontos_da_pergunta: int,
    total_atual: int = 0,
    limite_de_pontos: int | None = None,
) -> int:
    if not acertou:
        return 0

    if limite_de_pontos is None:
        return pontos_da_pergunta

    espaco_ate_o_limite = limite_de_pontos - total_atual
    if espaco_ate_o_limite <= 0:
        return 0
    return min(pontos_da_pergunta, espaco_ate_o_limite)


def chegou_no_limite(total_atual: int, limite_de_pontos: int | None) -> bool:
    if limite_de_pontos is None:
        return False
    return total_atual >= limite_de_pontos
