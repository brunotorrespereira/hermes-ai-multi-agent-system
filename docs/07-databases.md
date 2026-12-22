# 07 — Databases

HERMES uses two storage tiers: **SQLite** for the agent runtime (owned by Hermes Agent) and
**Supabase-managed PostgreSQL** for the domain data (owned by the project).

## SQLite — runtime state [Native]

| File | Scope | Contents |
|---|---|---|
| `state.db` | one per profile | Sessions, messages, tool calls, token usage, cost estimates |
| `kanban.db` | shared by all profiles | Cards, parents/links, runs, events, subscriptions |

- Lives on the container's named volume, in WAL mode. The official guidance to use a **named
  volume** instead of a bind mount (SQLite WAL, SELinux relabelling) was followed.
- The project only **reads** these files, in read-only mode, from hooks and diagnostic scripts:
  card limits, execution trace, cost and token measurement, audits [Custom].
- Board maintenance (e.g. archiving stale cards) always uses the official CLI, after a consistent
  backup via the SQLite backup API plus `integrity_check`.

## Supabase / PostgreSQL — domain data [Custom schema]

A dedicated Supabase project (PostgreSQL 17) separate from any other project, accessed by
dedicated least-privilege roles. Schema changes are versioned SQL files executed in single
transactions, each with a rollback script.

### Schema `hermes` — analyses

| Table | Contents |
|---|---|
| `trading_analises` | Timestamp, asset, timeframe, mode, cut-off, anonymised-date flag, bias, entry, stop, targets 1–2, risk-reward (points), validity, confidence, TITAN decision, JSON summary of the three specialists and sources |
| `trading_resultados` | Link to the analysis, recorded at, outcome, MFE and MAE in points, note |

- 12 CHECK constraints validate enums and values.
- RLS enabled; `PUBLIC` has no access.
- Writer role: SELECT + INSERT on these two tables only (no UPDATE/DELETE: append-only history).

### Schema `conhecimento` — RAG library

See [06-rag](06-rag.md). Tables `documentos` and `trechos` (with `vector(1024)`), plus
`SECURITY DEFINER` functions:

| Function | Caller | Purpose |
|---|---|---|
| `buscar` | read role (ORION's MCP) | Hybrid search |
| `estatisticas` | read role | Library statistics |
| `registrar_documento`, `inserir_trechos`, `remover_documento` | ingestion role (host script only) | Library maintenance |

`EXECUTE` is revoked from `PUBLIC`, `anon` and `authenticated`. A separate owner role (no login)
owns every object.

### pgvector

- Extension `vector` 0.8.2, enabled from the Supabase dashboard into the `extensions` schema.
- Cosine distance operator; exact search (no index) at the current size.

## Access model

| Role (purpose) | Can | Cannot |
|---|---|---|
| Analysis writer (HERMES MCP) | SELECT/INSERT two analysis tables | UPDATE, DELETE, CREATE, any other table |
| Library reader (ORION MCP) | EXECUTE `buscar`, `estatisticas` | Read tables directly, touch analysis tables |
| Library ingestion (host script) | Maintenance functions | Run from inside the agents |
| Object owner | Owns objects | Log in |

Role creation and privileged DDL are performed by the operator in the Supabase SQL editor; no agent
role has `CREATEROLE` or database-level `CREATE`. Passwords are generated on the server and only
SCRAM verifiers are pasted into the dashboard.

## Operational notes

- **Free-tier pause:** inactive free projects pause after a week. Both MCP servers fail closed
  (no data) and analyses continue.
- **Backups:** not included in the free tier; schema and migrations are kept as versioned files.
- Data volume is small (database ~11 MB before the library; library ~5.5 MB).
