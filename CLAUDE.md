# CLAUDE.md — Quizcord

Contexto para o assistente de IA que trabalha neste repositório. Leia inteiro antes de mexer em qualquer coisa.

## O que é

Quizcord é um bot de quiz para Discord. Membros de um servidor respondem perguntas (múltipla escolha) e acumulam pontos; existe ranking. As perguntas são cadastradas por administradores, pelo próprio Discord.

## Origem e acordo (importante)

- Pedido do **K.O**, de uma comunidade no Discord. As perguntas são de um livro dele.
- O projeto é feito **sem cobrança**, com a condição de ser **open source** (o próprio K.O exige isso: a Cloud-V, onde ele hospeda, só roda open source).
- O bot roda no **servidor do K.O** (que já roda outros serviços, da Lume). O autor do código **não tem acesso** a essa máquina.
- Escopo fechado na v1 (ver "Escopo"). Coisas novas são combinadas à parte; não expandir escopo por conta própria.
- O repositório também é **portfólio** do autor (Pedro Coronel, `wrkcoronel`). Qualidade de engenharia importa: testes, CI, decisões documentadas. Mas **sem overengineering**: nada de microsserviços, fila, Kubernetes, ORM pesado.

## Regra de ouro: conteúdo fora do código

- As perguntas do livro **nunca** entram no repositório. São do K.O.
- No repo só vão perguntas de exemplo, inventadas (`data/perguntas.exemplo.json` ou seed equivalente).
- Token do Discord e qualquer segredo vêm de variável de ambiente (`.env`, que está no `.gitignore`). Nunca commitar `.env` nem arquivos `.db`.

## Stack

| Camada | Escolha | Motivo |
|---|---|---|
| Linguagem | Python 3.12+ | O autor já domina |
| Discord | `discord.py` (2.x), slash commands (`app_commands`) e botões (`discord.ui.View`) | Lib madura, API gratuita |
| Banco | SQLite via `sqlite3` da stdlib, sem ORM | Um servidor só, poucos usuários; o banco é um arquivo, backup = copiar |
| Testes | `pytest` | |
| Deploy | Docker + `docker compose` | Isola do resto que roda no servidor do K.O; sobe com um comando |
| CI | GitHub Actions rodando lint + testes em cada push/PR | |
| Lint/format | `ruff` | Uma ferramenta só |

Desenvolvimento local: o autor usa Windows com WSL (Ubuntu). Rodar com `venv` direto no WSL; Docker só para validar a imagem antes de entregar.

## Modelo de dados

```sql
CREATE TABLE perguntas (
  id               INTEGER PRIMARY KEY,
  enunciado        TEXT    NOT NULL,
  alternativas     TEXT    NOT NULL,  -- JSON: lista de strings (2 a 5)
  resposta_correta INTEGER NOT NULL,  -- índice na lista de alternativas
  pontos           INTEGER NOT NULL DEFAULT 1,
  ativa            INTEGER NOT NULL DEFAULT 1,
  criada_em        TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE respostas (
  id            INTEGER PRIMARY KEY,
  pergunta_id   INTEGER NOT NULL REFERENCES perguntas(id),
  guild_id      TEXT    NOT NULL,
  usuario_id    TEXT    NOT NULL,     -- ID do Discord (snowflake) como texto
  resposta      INTEGER NOT NULL,
  acertou       INTEGER NOT NULL,
  pontos        INTEGER NOT NULL,     -- pontos ganhos nesta resposta (0 se errou)
  respondido_em TEXT    NOT NULL DEFAULT (datetime('now')),
  UNIQUE (pergunta_id, guild_id, usuario_id)
);
```

Decisões:

- **Não existe tabela de saldo.** Pontuação total = `SUM(pontos)` em `respostas`; ranking = mesmo `SUM` com `GROUP BY usuario_id`. Fonte única da verdade, nada para dessincronizar.
- `pontos` é gravado na resposta (e não só lido de `perguntas`) para que mudar o valor de uma pergunta não reescreva o histórico.
- O `UNIQUE` garante no banco que ninguém responde a mesma pergunta duas vezes, inclusive com dois cliques simultâneos. Tratar o `IntegrityError` como "já respondeu".
- `guild_id` já existe para não travar o bot num servidor só, mesmo que a v1 rode em um.
- Ativar `PRAGMA foreign_keys = ON` e `PRAGMA journal_mode = WAL` ao abrir a conexão.
- Migrações: arquivos SQL numerados em `migrations/` aplicados na inicialização, controlados por `PRAGMA user_version`. Sem ferramenta externa.

## Escopo da v1

Jogador:
- `/quiz` — envia uma pergunta ativa que o usuário ainda não respondeu, com botões das alternativas. Resposta é efêmera (só quem pediu vê) ou pública — **confirmar com o K.O**; padrão: efêmera.
- `/pontos [usuario]` — total de pontos.
- `/ranking` — top 10 do servidor.

Admin (restrito por cargo configurável, padrão via env `ADMIN_ROLE_ID`, ou permissão `Manage Guild`):
- `/pergunta add` — cria pergunta (modal do Discord para enunciado e alternativas).
- `/pergunta listar`
- `/pergunta desativar <id>` — desativa em vez de apagar, para não quebrar o histórico.
- `/pergunta importar` — importa um JSON anexado (para o K.O carregar as perguntas do livro de uma vez).

Fora da v1: painel web, temporadas/reset de pontos, tempo limite, perguntas de texto livre, múltiplos idiomas.

## Pontos em aberto (perguntar ao K.O, não decidir sozinho)

- Resposta efêmera ou pública no canal?
- Todas as perguntas valem o mesmo ou têm peso?
- Os pontos zeram em algum momento (temporada)?
- Sistema operacional do servidor dele e se já usa Docker.

## Estrutura sugerida

```
quizcord/
├── src/quizcord/
│   ├── __main__.py        # entrypoint: python -m quizcord
│   ├── bot.py             # client, carregamento dos cogs, sync de comandos
│   ├── config.py          # leitura de env
│   ├── db.py              # conexão, migrações
│   ├── repositorio.py     # queries (perguntas, respostas, ranking)
│   ├── pontuacao.py       # regra de negócio PURA, sem Discord nem banco
│   └── cogs/
│       ├── jogador.py
│       └── admin.py
├── migrations/001_inicial.sql
├── data/perguntas.exemplo.json
├── tests/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── .env.example
└── .github/workflows/ci.yml
```

Princípio: a regra de pontuação (`pontuacao.py`) e o acesso a dados (`repositorio.py`) não importam nada de `discord`. Assim dá para testar tudo com `pytest` e SQLite em memória, sem bot rodando. Os cogs só traduzem interação do Discord em chamadas a essas camadas.

## Testes mínimos

- Acerto soma os pontos da pergunta; erro soma 0.
- Responder duas vezes a mesma pergunta é recusado (inclusive via `UNIQUE`).
- Ranking ordena por pontos e desempata de forma determinística (quem chegou primeiro ao total).
- `/quiz` nunca entrega pergunta inativa nem já respondida pelo usuário.
- Importação de JSON valida formato (índice da resposta dentro da lista, 2 a 5 alternativas).

## Deploy

- `Dockerfile` baseado em `python:3.12-slim`, usuário não-root.
- `docker-compose.yml` com `restart: unless-stopped`, `env_file: .env` e volume `./data:/app/data` (o `.db` fica no host e sobrevive a rebuild).
- Variáveis: `DISCORD_TOKEN`, `DATABASE_PATH` (padrão `/app/data/quizcord.db`), `ADMIN_ROLE_ID` (opcional), `DEV_GUILD_ID` (opcional, para sincronizar comandos instantaneamente num servidor de teste).
- O K.O cria a aplicação no Discord Developer Portal e guarda o token no servidor dele. O autor usa um bot e um servidor de teste próprios.

## Convenções do autor

- Código, comentários, commits e documentação em **português**.
- **Commits**: seguir o padrão do repositório `Engine3D-Kit` do autor (ver o CLAUDE.md de lá). Autor do commit = o próprio Pedro (mesma identidade dos commits dele), com linha `Co-Authored-By` da IA. **Não** incluir link de sessão/chat da IA em commits ou PRs.
- **README**: curto e enxuto, sem badges e sem excesso de seções, no mesmo padrão dos outros repositórios do autor. Detalhe técnico mora neste CLAUDE.md e no código, não no README.
- Licença: open source obrigatório. **A definir com o autor** (MIT é o padrão sugerido; AGPL-3.0 se quiser obrigar quem roda modificado a abrir o código). Não criar `LICENSE` sem confirmar.

## Ordem de implementação

1. `pyproject.toml`, `config.py`, bot mínimo respondendo `/ping` num servidor de teste.
2. `db.py` + migração inicial + `repositorio.py`, com testes em SQLite em memória.
3. `pontuacao.py` com testes.
4. Cog do jogador (`/quiz` com botões, `/pontos`, `/ranking`).
5. Cog de admin.
6. Dockerfile, compose, CI.
7. Revisar README.
