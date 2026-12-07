## Como atualizar

```bash
cp data/quizcord.db data/quizcord-antes-X.Y.Z.db   # backup
# troque a versão da imagem no docker-compose.yml para X.Y.Z
docker compose pull && docker compose up -d
```

O banco é atualizado sozinho ao subir, mas o SQLite não volta sozinho.
Para desfazer, volte a versão antiga no `docker-compose.yml` e restaure o backup.
