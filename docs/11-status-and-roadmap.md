# 11 — Status and Roadmap

State as of **2026-12-21**.

## Component status

| Component | Status | Evidence / note |
|---|---|---|
| HERMES, ATLAS, ORION, TITAN | **Active** | Full analyses completed end to end and recorded |
| SOULs (4) | **Active** | Installed versions verified by hash in audits |
| ORION skills (13) | **Active** | Three skills read in every real analysis |
| Telegram interface | **Active** | Single allowed user |
| Kanban orchestration | **Active** | Sequential dispatch, 1 retry, ~4 s hand-off |
| Hooks: card limit, flow control, scope guard | **Active** | Local suites pass; approved in the consent allowlist |
| Hook: credit alert | **Active, not yet triggered** | Installed and tested; awaits a real 402/429 |
| Hook: execution trace | **Partial** | Active; parser fix for MCP result envelopes prepared, not applied |
| MCP `trading_db` | **Active** | Analyses and outcomes stored |
| **RAG** (`conhecimento_db`, pgvector, library) | **Implemented and tested** | 52 documents / 657 excerpts; hybrid retrieval validated (2026-12-01 test and 2026-12-21 real analysis) |
| **P5-2** (direct RAG tool, mandatory query, per-card quota) | **Not confirmed** | Two documented attempts stopped before changing anything; no record of successful installation or post-installation audit |
| SQLite runtime state | **Active** | Native |
| Supabase / PostgreSQL 17 / pgvector 0.8.2 | **Active** | Free tier; may pause after inactivity |
| Docker / EasyPanel / VPS | **Active** | Memory peak close to the limit is a known risk |
| OpenRouter + `gemini-3.8-flash` | **Active** | Prepaid balance |
| Google AI Studio fallback | **Pending** | Not configured |

## Roadmap

| Item | Status | Description |
|---|---|---|
| Confirm P5-2 | Pending | Run the read-only audit that recognises P5-2 and record the result |
| Execution-trace parser fix (P5-3) | Prepared | Unwrap untrusted-result envelopes; classify queries with / without excerpts / failed |
| Per-agent output-token limits | Deferred | Values measured; decision postponed |
| Quality validation (E4) | Deferred | Replay protocol, 10 training + 30 validation analyses on unseen days, baselines (always neutral, VWAP side, higher-timeframe trend), Wilson confidence intervals, calibration by confidence level; tools built and 15 local tests passing |
| Metrics and dashboards (E5) | Pending | After validation |
| Real market data (E9) | Research | OHLC sources for WIN/WDO; input today is chart screenshots |
| TITAN financial parameters | Pending | Capital, risk per trade, daily loss, max contracts |
| Restricted Supabase admin MCP | Designed | Scoped tokens; never enabled |
| Fallback provider | Pending | Fallback chain designed, not configured |
| CI/CD, off-site backups | Not implemented | — |

## Honest limitations

- **Analysis quality is unmeasured.** Only a handful of outcomes have been recorded, all positive,
  which indicates recording bias rather than skill. No claim of accuracy or profitability is made
  until the validation stage is completed.
- Contamination risk in replay: the model could recognise a historical day; mitigated by date
  anonymisation, not eliminated.
- The system depends on a single small VPS and a single gateway process.
