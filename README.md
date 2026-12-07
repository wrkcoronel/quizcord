<div align="center">

<img src="site/icone.png" alt="" width="96">

# Quizcord

Bot de quiz para Discord com pontos e ranking.

[![CI](https://github.com/wrkcoronel/quizcord/actions/workflows/ci.yml/badge.svg)](https://github.com/wrkcoronel/quizcord/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/docker-compose-blue.svg)](docker-compose.yml)
[![SQLite](https://img.shields.io/badge/banco-SQLite-blue.svg)](https://www.sqlite.org/)

[Site](https://wrkcoronel.github.io/quizcord/)

</div>

## O que é o projeto

Os membros do servidor respondem perguntas, ganham pontos e disputam o ranking.
Os admins cadastram as perguntas pelo próprio Discord, sem painel web.

Cada pergunta tem um tipo:

| Tipo | Como responde |
|---|---|
| `botoes` | Clica em um botão (2 a 5 opções) |
| `lista` | Escolhe numa lista (2 a 25 opções) |
| `texto` | Digita a resposta (sem diferença de acento ou maiúscula) |

Regras dos pontos:

- Acertou: a pergunta acaba para aquele jogador.
- Errou: a pergunta diz se ele pode tentar de novo ou se acabou.
- Os pontos podem ficar negativos, e o jogador continua jogando.
- Com limite de pontos, quem chega nele não recebe mais perguntas.

## Comandos

| Comando | Quem usa | O que faz |
|---|---|---|
| `/quiz` | todos | Recebe uma pergunta |
| `/pontos [usuario]` | todos | Mostra os pontos |
| `/ranking` | todos | Top 10 do servidor |
| `/pergunta add` · `listar` · `desativar` · `importar` | admin | Cuida das perguntas |
| `/placar ajustar` · `definir` · `limite` | admin | Muda os pontos de alguém |
| `/placar definir-todos` · `zerar` | admin | Muda os pontos de todos (pede confirmação) |

Admin é quem tem a permissão "Gerenciar servidor" ou o cargo do `ADMIN_ROLE_ID`.

## Arquitetura

| Parte | Arquivo |
|---|---|
| Liga o bot e carrega os comandos | `src/quizcord/bot.py` |
| Comandos do Discord | `src/quizcord/cogs/` |
| Regras de pontos e de resposta | `src/quizcord/pontuacao.py` |
| Perguntas e respostas no banco | `src/quizcord/repositorio.py` |
| Ranking, ajustes e limite | `src/quizcord/placar.py` |
| Tabelas do SQLite | `src/quizcord/migrations/` |

Os pontos não ficam salvos como saldo.
O total é a soma das respostas e dos ajustes dos admins.
Zerar o placar só marca a partir de onde contar, sem apagar nada.

## Como rodar

Precisa do Docker com o Compose.

```bash
git clone https://github.com/wrkcoronel/quizcord.git
cd quizcord
cp .env.example .env    # coloque o DISCORD_TOKEN
mkdir -p data
docker compose up -d --build
```

O banco fica em `data/quizcord.db`.
A pasta `data` precisa aceitar escrita do usuário 1000, que roda o bot.

Para importar perguntas, use `/pergunta importar` com um JSON no formato de
`data/perguntas.exemplo.json`.

## Desenvolvimento

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt -e .    # no Windows: .venv\Scripts\pip
.venv/bin/python -m quizcord
```

Antes de cada commit:

```bash
ruff format src tests
ruff check src tests
pytest -q
```

## Licença

[MIT](LICENSE)
