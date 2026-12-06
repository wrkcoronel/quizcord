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

O SQL fica em `src/quizcord/migrations/001_inicial.sql`. Tabelas:

| Tabela | Guarda |
|---|---|
| `perguntas` | Enunciado, `tipo` (`botoes`, `lista`, `texto`), alternativas ou respostas aceitas, pontos, `repetir_se_errar`, `ativa` |
| `respostas` | Cada resposta dada: pergunta, servidor, jogador, se acertou e os pontos ganhos |
| `ajustes` | Pontos dados ou tirados por um admin, com motivo e quem fez |
| `servidores` | Por servidor: marcadores da temporada e `limite_de_pontos` |

Decisões:

- **Não existe tabela de saldo.** Total = soma de `respostas.pontos` + soma de `ajustes.pontos` da temporada atual. Fonte única da verdade.
- `pontos` é gravado na resposta para que mudar o valor de uma pergunta não reescreva o histórico.
- **Pergunta encerrada para o jogador:** ele acertou, ou errou e a pergunta tem `repetir_se_errar = 0`. Encerrada nunca volta no `/quiz`. Quando repete, o bot não mostra a resposta certa ao errar.
- **Temporada:** `/placar zerar` não apaga nada. Grava em `servidores` o maior `id` de `respostas` e de `ajustes`. Só conta o que vem depois. Se o admin liberar as perguntas, `perguntas_desde_resposta` também avança e as respostas antigas deixam de encerrar perguntas.
- **Ajustes** podem deixar o total negativo. Negativado continua jogando.
- **Limite:** quem chega em `limite_de_pontos` não recebe mais perguntas. Um acerto que passaria do teto ganha só até o teto. Ajuste de admin pode passar do limite.
- **Duas respostas ao mesmo tempo:** a checagem e o `INSERT` rodam sem `await` entre eles, numa conexão só. No discord.py isso é atômico. Não há `UNIQUE`, porque perguntas que repetem precisam de várias linhas.
- `guild_id` existe para não travar o bot num servidor só.
- `PRAGMA foreign_keys = ON` e `PRAGMA journal_mode = WAL` ao abrir a conexão.
- Migrações: arquivos SQL numerados aplicados na inicialização, controlados por `PRAGMA user_version`.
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
- `/placar ajustar`, `definir`, `definir-todos`, `zerar`, `limite` — mexer nos pontos. `definir-todos` e `zerar` pedem confirmação por botão.

Tipos de pergunta (decidido com o autor): `botoes` (2 a 5 alternativas), `lista` (2 a 25, menu de seleção) e `texto` (resposta digitada, comparada sem acento, sem maiúscula e sem espaço sobrando contra `respostas_aceitas`).

Fora da v1: painel web, tempo limite, múltiplos idiomas.

## Pontos em aberto (perguntar ao K.O, não decidir sozinho)

- Resposta efêmera ou pública no canal?
- Todas as perguntas valem o mesmo ou têm peso?
- Sistema operacional do servidor dele e se já usa Docker.

## Estrutura sugerida

```
quizcord/
├── src/quizcord/
│   ├── __main__.py        # entrypoint: python -m quizcord
│   ├── bot.py             # client, carregamento dos cogs, sync de comandos
│   ├── config.py          # leitura de env
│   ├── db.py              # conexão, migrações (SQL em src/quizcord/migrations/)
│   ├── modelos.py         # Pergunta, NovaPergunta e validação
│   ├── repositorio.py     # queries (perguntas, respostas, ranking)
│   ├── pontuacao.py       # regra de negócio PURA, sem Discord nem banco
│   └── cogs/
│       ├── jogador.py
│       └── admin.py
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
- Pergunta encerrada (acertou, ou errou sem repetir) é recusada e não volta no sorteio.
- Zerar não apaga histórico; liberar ou não as perguntas funciona; ajuste pode deixar negativo; limite corta o ganho.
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
