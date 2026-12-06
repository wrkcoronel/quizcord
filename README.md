# Quizcord

Bot de quiz para Discord com pontuação acumulada e ranking.

Os membros respondem perguntas de múltipla escolha por slash commands e botões, acumulam pontos e disputam o ranking do servidor. Os administradores cadastram as perguntas pelo próprio Discord, sem painel web.

## Como funciona

- **Python + discord.py**: slash commands e botões.
- **SQLite**: o banco é um arquivo só. A pontuação não fica salva num saldo: ela é calculada a partir das respostas, então há uma única fonte da verdade.
- **Uma resposta por pergunta**: garantido por restrição no banco, não só na aplicação.
- **Perguntas fora do código**: o repositório traz apenas exemplos, e cada servidor usa as suas.
- **Docker Compose**: deploy self-hosted com um comando.

## Comandos

| Comando | Quem usa | O que faz |
|---|---|---|
| `/quiz` | todos | Recebe uma pergunta ainda não respondida |
| `/pontos` | todos | Mostra a pontuação |
| `/ranking` | todos | Top 10 do servidor |
| `/pergunta add` · `listar` · `desativar` · `importar` | admin | Gerencia as perguntas |

## Rodando

```bash
cp .env.example .env   # preencha o DISCORD_TOKEN
docker compose up -d
```

## Desenvolvimento

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m quizcord
```
