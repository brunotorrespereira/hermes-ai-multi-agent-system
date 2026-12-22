# Docker and YAML configuration

| File | What it shows |
|---|---|
| `profile-config.example.yaml` | A Hermes Agent profile: model, turn/budget limits, disabled toolsets, Kanban dispatch, Telegram display, cron |
| `docker-compose.example.yml` | The EasyPanel service expressed as Docker Compose (the documented plan B) |
| `easypanel-service.md` | The EasyPanel field-by-field specification and the entrypoint gotcha |
| `.env.example` | Variable **names** only |

All keys used are native Hermes Agent configuration keys [Native]; the values are HERMES
decisions [Custom].

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Config files | One `config.yaml` per profile (4), changed only through `hermes config set` on a copy, with semantic diff and verified backup | One merged, annotated example **[SIMPLIFIED]** |
| Per-profile values | Different turn limits, toolsets and search caps per agent | Coordinator values, specialist differences in comments **[SIMPLIFIED]** |
| Deployment | EasyPanel (Docker Swarm) | Compose equivalent, not used in production **[ADAPTED]** |
| Volume name / paths | Real names | Placeholders **[ADAPTED]** |
| Secrets | Written by `hermes setup` into the volume | Names only **[OMITTED]** |
