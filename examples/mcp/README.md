# MCP stdio server (Python)

`trading_db_server.py` is a minimal **Model Context Protocol** server speaking JSON-RPC 2.0 over
stdin/stdout, modelled on HERMES' `trading_db` server (the coordinator's only path to the analysis
database).

## Design points shown

- **No MCP SDK dependency.** The protocol subset the agent framework needs (`initialize`, `ping`,
  `tools/list`, `tools/call`) is implemented directly in ~50 lines, so the server has one
  dependency (`psycopg`) and a tiny audit surface.
- **Fixed tools, no free SQL.** Each tool is a Python function with a strict JSON Schema
  (`additionalProperties: false`) *and* server-side validation (the model may ignore the schema).
- **Enum normalisation.** Accents and case are normalised before matching (`viável` → `VIAVEL`).
- **Append-only writes.** Two INSERT tools and one bounded SELECT tool (≤ 20 rows); no UPDATE or
  DELETE anywhere.
- **Statement timeout** on every transaction; read queries run in a read-only transaction and are
  rolled back.
- **Errors never leak internals.** Validation errors return a clear message; unexpected errors
  return only the exception class name.
- **The database role enforces the same limits** (see [`../sql/`](../sql/)): the code is one layer,
  not the only one.

## Files

| File | Purpose |
|---|---|
| `trading_db_server.py` | The server |
| `test_trading_db_server.py` | Protocol and validation tests (no database, no network) |
| `mcp_config.yaml` | How the server is registered on a single Hermes profile |

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Credentials | Separate root-owned file, readable by the gateway group only | `TRADING_DB_DSN` environment variable **[ADAPTED]** |
| Identifiers | Portuguese function/variable names | English names; tool names and enum values kept **[ADAPTED]** |
| Fields | 17-column analysis record | Reduced field set **[SIMPLIFIED]** |
| Query tool | Filters by id, asset, mode, date; aggregates outcomes; returns the JSON summary when an id is given | Filters by asset and limit only **[SIMPLIFIED]** |
| Interpreter | Isolated venv, `python -I` shebang | Plain `python3` **[ADAPTED]** |

## Try it

```sh
python3 -m unittest test_trading_db_server -v

# Manual handshake (no database needed for initialize / tools/list):
printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | python3 trading_db_server.py
```
