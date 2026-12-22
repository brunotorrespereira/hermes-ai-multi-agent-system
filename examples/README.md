# HERMES — Sanitized Technical Examples

Working, self-contained examples derived from the real HERMES implementation. They show the
patterns the project uses; they are **not** the production files.

| Folder | Topic | Runnable locally |
|---|---|---|
| [`mcp/`](mcp/) | MCP stdio server in Python with fixed, validated tools | Yes (tests need no database) |
| [`rag/`](rag/) | Knowledge schema, hybrid search (pgvector + full-text + RRF), retrieval MCP server | SQL needs PostgreSQL + pgvector |
| [`skills-and-souls/`](skills-and-souls/) | SOUL instruction files and a Skill | Documentation only |
| [`hooks/`](hooks/) | Kanban control hooks (card limit, scope guard, credit alert) | Yes (tests use a temporary SQLite DB) |
| [`sql/`](sql/) | Analysis tables, CHECK constraints, RLS, least-privilege roles, privilege tests | Needs PostgreSQL |
| [`config/`](config/) | Hermes profile YAML, MCP/hooks blocks, Docker Compose equivalent of the EasyPanel service | Templates |
| [`operations/`](operations/) | Backup, guarded change installer, rollback, consistent SQLite backup | Templates (dry-run friendly) |

## How to read the adaptation markers

Every example file starts with a header stating its origin. Inside the code:

| Marker | Meaning |
|---|---|
| `[ADAPTED]` | Same logic as production, but renamed, translated or reorganised (e.g. Portuguese identifiers → English comments, file-based config → environment variables) |
| `[SIMPLIFIED]` | Production logic reduced to its essential idea; edge cases removed |
| `[OMITTED]` | Production behaviour intentionally left out; described in a comment |
| *(no marker)* | Logic faithful to production |

Domain identifiers that are part of the real data contract (tool names such as
`trading_registrar_analise`, enum values such as `VIAVEL PARA ESTUDO`, schema names such as
`conhecimento`) are kept in their original Portuguese so the examples match the documentation.

## Sanitization rules applied

- No credentials, tokens, keys, passwords, IPs, hostnames or account identifiers.
- No real file-system locations of secrets; paths are placeholders (`/data/...`, `$HERMES_HOME`).
- Production database role names replaced by generic names (`app_writer`, `kb_reader`, `kb_owner`,
  `kb_ingest`).
- No file hashes, task IDs, backup directory names or personal data.
- No production file is copied in full; every example is rewritten and reduced.

## Running the local tests

```sh
cd examples
python3 -m unittest discover -s mcp -p 'test_*.py' -v
python3 -m unittest discover -s hooks -p 'test_*.py' -v
```

Requires Python 3.10+ only (standard library). `psycopg` is needed only to talk to a real database.
