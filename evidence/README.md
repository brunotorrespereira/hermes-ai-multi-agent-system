# HERMES — Test Evidence

Technical reports built **only from existing records**. No new test was executed to produce them.

| Part | Scope | Source of records |
|---|---|---|
| [`historical/`](historical/) | Tests and audits of the real HERMES system (Nov–Dec 2026) | Read-only collection reports and stage logs of the original project |
| [`portfolio/`](portfolio/) | Tests of the sanitized examples in this repository (2026-12-22) | Command output recorded during the portfolio work session |

The two parts are kept separate on purpose: **historical evidence describes the production
system**; **portfolio evidence describes only the example code** in `examples/` and the diagrams.
A passing example test says nothing about production, and vice versa.

## Historical reports

| # | Report | Topics |
|---|---|---|
| 01 | [Integrated tests and performance](historical/01-integrated-tests-and-performance.md) | End-to-end analyses, timings, per-agent runs |
| 02 | [Costs and tokens](historical/02-costs-and-tokens.md) | Cost per analysis, token distribution, spending ceiling, HTTP 402 |
| 03 | [RAG](historical/03-rag.md) | Ingestion, retrieval tests, real usage, defects, P5-2 status |
| 04 | [MCP, database and permissions](historical/04-mcp-database-permissions.md) | `trading_db`, roles, RLS, privilege tests |
| 05 | [Security and configuration audit](historical/05-security-configuration-audit.md) | R4 v4 audit, isolation, hooks, exposure |
| 06 | [Incidents, installers and rollback](historical/06-incidents-and-rollback.md) | Failed installs, automatic rollbacks, root-cause analyses |
| 07 | [Test-suite register](historical/07-test-suite-register.md) | Every recorded local/offline suite and its result |

## Portfolio report

| Report | Topics |
|---|---|
| [Example and diagram tests](portfolio/01-example-tests.md) | MCP, hooks, RAG server, SQL on a disposable PostgreSQL, operations scripts, diagram rendering, sanitization checks |

## Evidence rules applied

1. **Only recorded values.** Every number comes from a collection report, an audit output or a
   stage log. Derived values (sums, time spans) are labelled *computed* and the inputs are stated.
2. **Read-only origins.** All historical collections (D0, D1, K2-0, K3-0, P4-0, P5-0, P5-2-0,
   R4 v4) were read-only scripts that made no AI calls and changed nothing.
3. **Estimates are labelled.** Costs from the agent framework's `state.db` are *estimates*; the
   provider dashboard is the official figure. Both are shown where available.
4. **Unknowns stay unknown.** Where a record does not exist (e.g. confirmation of P5-2), the report
   says so instead of inferring.

## Sanitization

Removed from every report: credentials, keys, tokens, IP addresses, hostnames, container/network
IDs, process IDs, session IDs, task IDs, file hashes, backup directory names, secret file locations,
account balances, personal data stored in agent memory, and details of unrelated services sharing
the host. Market prices that appear in analysis outputs are omitted as unnecessary.

## Source glossary

| Name | What it is | Date (UTC) |
|---|---|---|
| E7 / E8 / E8b | Controlled reactivation and first integrated tests | 2026-11-30 → 12-01 |
| TI-2 / TI-3 | Integrated-test audits after optimisation T1 | 2026-12-01 |
| K2-0, K3-0 | Read-only diagnostics of failed analyses | 2026-12-03 |
| D0 | General read-only diagnosis (host, container, config, usage, board) | 2026-12-17 22:21 |
| R4 v4 | Read-only audit (container, database, provider keys) | 2026-12-17 |
| P4-0 | Read-only output-token measurement per agent | 2026-12-18 00:01 |
| P5-0, P5-2-0 | Read-only RAG / trace diagnostics | 2026-12-18 |
| D1 | Read-only per-run collection of recent analyses | 2026-12-21 15:20 |
| P5-3-0 | Read-only check of one real RAG response | 2026-12-21 |
