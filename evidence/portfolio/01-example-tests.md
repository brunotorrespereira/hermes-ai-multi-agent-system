# Portfolio Example and Diagram Tests (2026-12-22)

Scope: **only** the sanitized code and diagrams in this repository. These tests ran on a local
workstation during the portfolio work session; none touched the production server, database or
agents. Results below are copied from the recorded command output of that session.

## 1. MCP server example (`examples/mcp/`)

| Test | Result |
|---|---|
| `test_trading_db_server.py` (protocol, validation, fake DB) | **11 tests, OK** (0.003 s) — run twice: in the folder and via `unittest discover` from `examples/` |
| Manual stdio handshake (`initialize`, `tools/list`) | Correct JSON-RPC responses; 3 tools listed |

Covered: version negotiation, notifications ignored, unknown method `-32601`, out-of-scope asset
rejected, extra fields rejected, boolean-as-number rejected, limit bounds, accent-insensitive enums,
outcome requires an existing analysis, unexpected errors do not leak details.

## 2. RAG retrieval server example (`examples/rag/knowledge_server.py`)

| Test | Result |
|---|---|
| stdio smoke test, invalid query (`"x"`) | **First run exposed a defect**: the error came back as `failure (Invalid)` because the module defined its own exception class, different from the one the shared RPC layer catches |
| Fix | The server now reuses the RPC layer's `Invalid` class |
| Re-run, invalid query | `consulta must have 3..300 characters` (correct) |
| Re-run, valid query without database driver | `ok=false`, `library unavailable (ModuleNotFoundError)`, guidance "continue with SOUL and skills" — graceful degradation as designed |

## 3. Hook examples (`examples/hooks/`)

| Test | Result |
|---|---|
| `test_card_limit.py` (temporary SQLite board) | **7 tests, OK** (0.59 s) |
| `credit_alert.py` with a missing board | Logged `failure OperationalError; nothing else changed`, **exit 0** (observer never breaks the dispatcher) |
| `scope_guard.py` with `search_files` | Block JSON printed, **exit 2** |

Card-limit cases: 3 cards of one batch allowed and 4th blocked; new analysis blocked while one is
live; inert blocked card not counted; window without room for a full analysis blocks all;
`kanban_unblock` refused; worker and deny modes blocked; missing board → fail closed.

## 4. SQL examples on a disposable PostgreSQL

Environment: local container from image `pgvector/pgvector:pg17` with a throwaway password, schema
`extensions` created and `vector` installed. The container and image were **removed** afterwards.

| File | Result |
|---|---|
| `sql/analyses_schema.sql` | Applied; in-transaction post-check passed (17/7 columns, 12 checks) |
| `sql/analyses_schema.sql` re-run | `ABORTED: tables already exist (nothing changed)` |
| `sql/roles_and_rls.sql` | Applied |
| `sql/verify_privileges.sql` as `app_writer` | INSERT + SELECT succeeded; UPDATE → permission denied; DELETE → permission denied; asset `PETR4` → CHECK violation; `CREATE TABLE` in `hermes` and `public` → permission denied; privilege matrix: only SELECT and INSERT true; final `ROLLBACK` |
| `rag/schema.sql` | Applied |
| `rag/hybrid_search.sql` | Applied; verification: `buscar`, `insert_excerpts`, `register_document` all `SECURITY DEFINER` with fixed `search_path`; `kb_reader` can execute `buscar` only; `public` cannot execute any |

Hybrid-search behaviour with synthetic data (2 documents, 3 excerpts, one-hot test vectors):

| Query | Result |
|---|---|
| Lexical only, 6-term query "Dow theory primary trend higher highs confirmation" | 1 row returned (the AND-query defect of the original version does not occur) |
| Hybrid, vector identical to excerpt 2 + matching text | Excerpt 2 ranked first, score 0.0328 (= 2/61, present in both branches) |
| Topic filter `fibonacci` | Only the Fibonacci excerpt returned |
| `kb_reader` selecting from `kb.trechos` directly | `permission denied for table trechos` |

Note: the first attempt to load test data failed because of a cast-precedence error **in the ad-hoc
test script** (not in the examples); the script was corrected and re-run.

## 5. Operations scripts (`examples/operations/`)

Run in a temporary directory with a stub `hermes` command (pause/resume/config check) and a stub
`chown`.

| Scenario | Expected | Result |
|---|---|---|
| `sh -n` syntax check of the 3 shell scripts | OK | OK ×3 |
| `backup.sh` | Directory with file + verified `SHA256SUMS` | OK |
| `sqlite_backup.py` | Consistent copy, integrity ok | `backup ok, integrity: ok` |
| `apply_change.sh`, normal path | exit 0, new content, agent resumed | **exit 0**, content `new`, pause flag removed |
| `apply_change.sh`, installed file not the expected version | exit 1, nothing changed | **exit 1** |
| `apply_change.sh`, open card on the board | exit 1, nothing changed | **exit 1** |
| `apply_change.sh`, post-validation failure (stub `config check` fails) | automatic rollback, exit 3 | **exit 3**, content restored to `old`, agent resumed |
| `rollback.sh` with explicit file | restored | **exit 0**, `old` |
| `rollback.sh` again, from manifest | idempotent | **exit 0**, "already equal to backup" |

During this work one validation line in `apply_change.sh` was replaced by an explicit file-mode
check (`555`) before the tests above were run.

## 6. Diagrams (`diagrams/architecture.md`)

All 7 Mermaid diagrams rendered with `@mermaid-js/mermaid-cli` 11 without syntax errors — once after
creation and again after the status update.

## 7. Sanitization checks

| Check | Result |
|---|---|
| Pattern scan of `docs/`, `diagrams/`, `examples/` for IPs, server paths, production role names, task IDs, backup names, e-mail, excluded integrations | No matches |
| Line similarity of example code vs. production files | `trading_db_server.py` 19% · `knowledge_server.py` 19% · `card_limit.py` 3% · `credit_alert.py` 9% · `hybrid_search.sql` 39% (search function intentionally kept faithful) |

## 8. What these tests do not cover

- `knowledge_server.py` was not run against a real database with real embeddings.
- `apply_change.sh` / `rollback.sh` ran with stubs, not inside the real agent container.
- `profile-config.example.yaml`, `hooks_config.yaml`, `mcp_config.yaml` and the Compose file were
  not loaded by Hermes Agent or Docker.
