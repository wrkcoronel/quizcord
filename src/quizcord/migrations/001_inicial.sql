CREATE TABLE perguntas (
    id                INTEGER PRIMARY KEY,
    enunciado         TEXT    NOT NULL,
    tipo              TEXT    NOT NULL CHECK (tipo IN ('botoes', 'lista', 'texto')),
    alternativas      TEXT,
    resposta_correta  INTEGER,
    respostas_aceitas TEXT,
    pontos            INTEGER NOT NULL DEFAULT 1,
    repetir_se_errar  INTEGER NOT NULL DEFAULT 0,
    ativa             INTEGER NOT NULL DEFAULT 1,
    criada_em         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);

CREATE TABLE respostas (
    id            INTEGER PRIMARY KEY,
    pergunta_id   INTEGER NOT NULL REFERENCES perguntas(id),
    guild_id      TEXT    NOT NULL,
    usuario_id    TEXT    NOT NULL,
    resposta      TEXT    NOT NULL,
    acertou       INTEGER NOT NULL,
    pontos        INTEGER NOT NULL,
    respondido_em TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);

CREATE INDEX respostas_por_jogador ON respostas (guild_id, usuario_id, pergunta_id);

CREATE TABLE ajustes (
    id         INTEGER PRIMARY KEY,
    guild_id   TEXT    NOT NULL,
    usuario_id TEXT    NOT NULL,
    pontos     INTEGER NOT NULL,
    motivo     TEXT    NOT NULL,
    admin_id   TEXT    NOT NULL,
    criado_em  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);

CREATE INDEX ajustes_por_jogador ON ajustes (guild_id, usuario_id);

CREATE TABLE servidores (
    guild_id                 TEXT    PRIMARY KEY,
    pontos_desde_resposta    INTEGER NOT NULL DEFAULT 0,
    pontos_desde_ajuste      INTEGER NOT NULL DEFAULT 0,
    perguntas_desde_resposta INTEGER NOT NULL DEFAULT 0,
    limite_de_pontos         INTEGER
);
