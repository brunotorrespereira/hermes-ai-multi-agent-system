# 04 — MCP, Database and Permissions (historical)

## 1. `trading_db` installation results (E6, 2026-11-30)

| Step | Recorded result |
|---|---|
| E6-5 tables | `trading_analises` (17 columns) and `trading_resultados` (7 columns); **12 CHECK constraints**; RLS enabled; `PUBLIC` without access; pre-existing tables preserved |
| E6-6 writer role | Created with a server-generated password; no administrative attributes; connection limit 3 |
| E6-7 grants + privilege test | USAGE on schema; SELECT/INSERT + **4 RLS policies**; UPDATE / DELETE / CREATE and legacy tables **blocked**; **0 failures** (test ran as the role, inside a transaction, rolled back) |
| E6-8a runtime | Isolated virtualenv with `psycopg` 3.2.13; the framework's own environment unchanged |
| E6-8b server install | Server code root-owned (mode 555); credential file root:group (mode 640); **9/9** tests |
| E6-9 profile config | `mcp_servers.trading_db` only on the coordinator; `hermes mcp test` listed exactly the 3 tools; specialists without MCP |
| E6-11 credential rotation | The role's password rotated by the role itself after its verifier had been displayed once; old password **rejected** |
| R3 review | Installed server and SOUL versions synchronised back into the repository and approved |

## 2. Privilege audit (R4 v4, 2026-12-17, read-only transaction as the writer role)

| Check | Result |
|---|---|
| Login as writer role | ok |
| No administrative privileges; connection limit 3 | ok |
| `trading_analises` privileges | **S I - - -** (SELECT, INSERT only) |
| `trading_resultados` privileges | **S I - - -** |
| Access to 3 legacy tables | none (ok ×3) |
| CREATE on schema and database | none |
| RLS policies for the role | 4 found (4 expected) |
| Records | 12 analyses, 5 outcomes |
| **Database alerts** | **0** |

## 3. RAG reader role (E3-2, see report 03)

Login validated; EXECUTE on the search function only; direct table access and other forbidden
operations attempted and **all failed as expected**; 0 failures.

## 4. MCP usage recorded (D0, executed tool messages)

| Tool | Agent | Count | Window |
|---|---|---|---|
| `trading_registrar_analise` | HERMES | 13 total, 11 since 12-01 | all / trading phase |
| `trading_registrar_resultado` | HERMES | 5 since 12-01 | trading phase |
| `conhecimento_buscar` | ORION | 1 since 12-01 (test) + 2 on 12-21 (D1) | — |
| Legacy integration tools | TITAN | 0 since 12-01 (only in the earlier phase); server `enabled: false` | — |

Coordinator `tool_describe` calls before registering (9 since 12-01) were recorded as one extra
model round per analysis caused by the tool-search bridge.

## 5. MCP configuration verified (R4 v4)

| Profile | MCP enabled | Tool allowlist |
|---|---|---|
| default (HERMES) | `trading_db` | restricted to the 3 tools |
| engenharia (ORION) | `conhecimento_db` | restricted to `conhecimento_buscar` |
| pesquisa (ATLAS) | none | — |
| automacoes (TITAN) | none (legacy server disabled) | — |

Server files root-owned (mode 555); credential files root:group (640, content not read); the agent
user cannot modify either.
