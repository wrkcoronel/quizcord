import logging
import sys

from quizcord.bot import QuizBot
from quizcord.config import ErroDeConfiguracao, carregar_config


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    try:
        config = carregar_config()
    except ErroDeConfiguracao as erro:
        sys.exit(f"Erro de configuração: {erro}")

    QuizBot(config).run(config.discord_token, log_handler=None)


if __name__ == "__main__":
    main()
