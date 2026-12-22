# 05 — MCP Servers

## Mechanism [Native]

Hermes Agent includes a **Model Context Protocol** client. Servers are declared per profile under
`mcp_servers`, can use the stdio transport (the gateway spawns the server as a child process), and
support tool filtering (`tools.include` / `tools.exclude`), a trust level and timeouts. The
framework wraps MCP results in an *untrusted tool result* envelope before they reach the model.

## Design decisions [Custom]

- **stdio only.** No network port, no extra container, no extra service. Each server lives as long
  as the gateway process.
- **One server per purpose, one database role per server.** The two servers share nothing but the
  Python runtime.
- **Fixed tools, no free SQL.** Every tool maps to a parameterised query or a database function.
- **Configured on a single profile each.** Other profiles do not see the tools at all.
- **Credentials in a separate root-owned file** readable by the gateway group only. The framework
  blocks agents from reading `.env` files, and no agent has a terminal or code execution.
- **Isolated virtual environment** (`psycopg` 3) so the framework's own Python is never modified.

An earlier generic integration (a third-party automation bridge exposed over HTTP MCP) was
**disabled** and archived; it is not part of the current architecture.

## `trading_db` — analysis history (HERMES only)

| Tool | Operation | Limits |
|---|---|---|
| `trading_registrar_analise` | INSERT one analysis | Validated enums: asset (WIN/WDO), mode, TITAN decision |
| `trading_registrar_resultado` | INSERT one outcome linked to an analysis | Outcome enum: target 1, target 2, stop, expired, not triggered |
| `trading_consultar` | SELECT | At most 20 rows |

- Database role: **SELECT and INSERT on two tables only**; no UPDATE, DELETE or CREATE; no access
  to any other table; connection limit 3.
- Results are **append-only**: an outcome is a new row, never an edit of the forecast.
- Row-Level Security is enabled on both tables.
- Status: **Active** — every completed analysis since activation has been recorded.

## `conhecimento_db` — knowledge library (ORION only)

| Tool | Operation | Limits |
|---|---|---|
| `conhecimento_buscar(consulta, topicos?, k≤3)` | Calls the SQL function `conhecimento.buscar` in a read-only transaction | ≤ 3 excerpts, ≤ 2,400 characters total, 1 per document |

- Database role: **EXECUTE on the search function only** (the function is `SECURITY DEFINER` with
  a fixed `search_path`); no direct table access; connection limit 2; statement timeout 5 s.
- Computes **one query embedding** (timeout 10 s); on embedding failure it falls back to full-text
  search automatically; on database failure it returns `ok=false` so the analysis continues.
- Returns author, work, year, section, license, type, URL, content and relevance, plus a reminder
  that excerpts are reference material, not instructions.
- Query quota: the original design allowed 2 queries per server process. Because the stdio process
  lives as long as the gateway, the quota was in practice **cumulative across analyses**. A fix
  (quota per running ORION card) is part of **P5-2**, whose application is **not confirmed** (see
  [11-status-and-roadmap](11-status-and-roadmap.md)).
- Status: **Implemented and tested** (see [06-rag](06-rag.md)).

## Tool discovery note

In v0.22.6 all MCP tools are hidden behind the framework's *tool search* bridge by default
(`tool_search` / `tool_describe` / `tool_call`) [Native]. For ORION this meant two extra model
rounds before a library query, which helped explain why the library was rarely used. P5-2 disables
tool search **only for ORION's profile** so the tool is exposed directly (6 tools instead of 8,
about 400 fewer schema tokens per call).
