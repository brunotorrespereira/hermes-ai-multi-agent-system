# HERMES — AI Multi-Agent System

**A production multi-agent system for structured trading analysis, built on Hermes Agent and
operated on a self-managed VPS.**

[![CI (portfolio examples)](https://github.com/brunotorrespereira/hermes-ai-multi-agent-system/actions/workflows/ci.yml/badge.svg)](https://github.com/brunotorrespereira/hermes-ai-multi-agent-system/actions/workflows/ci.yml)

`AI Engineering` · `Multi-Agent Systems` · `MCP` · `RAG` · `PostgreSQL / pgvector` · `Docker` · `DevOps`

---

## Overview

HERMES is a real system I designed, deployed and operate. A user sends a chart screenshot to a
Telegram bot; a coordinator agent splits the request into three tasks on a Kanban board; three
specialist agents produce a macro context, a technical plan and a risk verdict; the coordinator
merges them, records the result in PostgreSQL and replies in Telegram.

**Objective:** produce consistent, auditable, low-cost analyses with strict control over what each
agent can do, how much it can spend and how every change to production is applied and reverted.

The system is an **analysis assistant**. It places no orders and has no access to any brokerage.

## Multi-agent architecture

```mermaid
flowchart LR
    U[User] -->|chart + command| TG[Telegram]
    TG --> H[HERMES<br/>coordinator]
    H -->|3 cards per analysis| KB[(Kanban<br/>SQLite)]
    KB --> A[ATLAS<br/>macro research]
    KB --> O[ORION<br/>technical analysis]
    A -->|handoff| T[TITAN<br/>risk verdict]
    O -->|handoff| T
    T -->|completion wakes| H
    O -->|MCP: conhecimento_db| RAG[(RAG library<br/>pgvector)]
    H -->|MCP: trading_db| DB[(Supabase<br/>PostgreSQL 17)]
    H & A & O & T -.->|LLM calls| OR[OpenRouter<br/>Gemini Flash]
    H -->|final answer| TG
```

| Agent | Role | Tools |
|---|---|---|
| **HERMES** | Coordinator: validates the request, creates exactly 3 cards, merges results, records them | Kanban, memory, `trading_db` MCP (3 tools) |
| **ATLAS** | Macro and news context up to the analysis cut-off | Web search (capped), file read |
| **ORION** | Technical plan from the chart image, 13 technical-analysis skills | Vision, file read, `conhecimento_db` MCP (1 tool) |
| **TITAN** | Risk/feasibility verdict in a fixed one-line format | None — reads the two parent handoffs only |

All agents run as profiles of one Hermes Agent container (non-root, 1.5 GiB limit, no published
ports, Telegram via long polling) deployed with EasyPanel on a VPS.

Full diagrams (7, Mermaid): [`diagrams/architecture.md`](diagrams/architecture.md)

## Technology stack

| Layer | Technologies |
|---|---|
| Agent framework | Hermes Agent v0.22.6 (Nous Research): profiles, SOULs, skills, Kanban dispatcher, hooks |
| LLM | Google Gemini Flash via OpenRouter, reasoning `medium`, one API key per agent |
| Tool protocol | Model Context Protocol (stdio servers in Python, `psycopg` 3) |
| Retrieval | PostgreSQL full-text + pgvector cosine search, Reciprocal Rank Fusion; `bge-m3` embeddings (1024-d) |
| Data | Supabase PostgreSQL 17 (RLS, CHECK constraints, least-privilege roles); SQLite (Kanban) |
| Infrastructure | Docker (s6-overlay), Docker Swarm via EasyPanel, AlmaLinux 9 VPS |
| Interface | Telegram bot |
| Operations | Bash/Python installers with verified backups, automatic rollback and read-only audits |

## My custom implementations

The framework provides agents, profiles, the Kanban dispatcher and the hook mechanism. On top of
it, I built:

- **Agent design** — four SOULs with a single-round tool protocol and fixed output contracts, plus
  13 technical-analysis skills for ORION.
- **Two MCP servers** — `trading_db` (append-only writes, 3 fixed tools, strict input validation)
  and `conhecimento_db` (one search tool, execute-only database role).
- **Hybrid RAG library** — 52 curated documents / 657 excerpts, schema and security-definer search
  function, vector + full-text fusion with size limits per answer.
- **Orchestration control hooks** — card limit per analysis and per time window (file locks,
  reservations), wake-only coordination instead of polling, scope guard against reading unrelated
  cards, credit-exhaustion alert, execution trace in the final answer.
- **Database security** — schema with 12 CHECK constraints, RLS policies, roles limited to
  `SELECT`/`INSERT`, credential rotation.
- **Cost control** — diagnosis of an HTTP 402 caused by worst-case token reservation, retry and
  cooldown policy, per-agent turn and search limits, output-token measurement.
- **Change management** — every production change shipped as an installer: pre-conditions →
  pause → verified backup → tests → atomic swap → validation → automatic rollback.
- **Read-only audits** — diagnostic scripts that check configuration, permissions, hooks, database
  privileges and board state without AI calls.

Details, separated into *native* and *custom*: [`docs/01-overview.md`](docs/01-overview.md)

## Test results and verified metrics

All figures come from existing records; sources are cited in [`evidence/`](evidence/).

| Metric | Result |
|---|---|
| Cost per complete analysis | **US$ 0.20–0.27** (recorded: 0.203, 0.2342, 0.2643, 0.265) |
| Analysis duration | **~2–3 min**; specialist pipeline 127–169 s in 5 real analyses |
| Dispatcher wait per analysis | 107 s → **4 s** after tuning |
| Coordinator polling cost | 58 board reads / US$ 0.61 → **1 read** per analysis |
| Output truncation | **0** responses cut by token limit (4 agents, trading phase) |
| RAG ingestion | 52 documents, 657 excerpts, **0 errors**, US$ 0.0006 total |
| RAG in production | Hybrid retrieval confirmed (`ok`, 3 excerpts) in a real analysis |
| Database privileges | Writer role limited to SELECT/INSERT, 4 RLS policies — audit **0 alerts** |
| Security/config audit | Container, database and key sections — **0 alerts** |
| Hook test suites | 53 + 37 tests passed **before and after** installation in the container |
| Rollback | A failed production install (exit 3) was **automatically rolled back**; audit confirmed prior state |
| Memory stability | 0 OOM kills after raising the limit to 1.5 GiB |

Portfolio examples were also tested locally: MCP server (11 tests), hooks (7 tests), SQL schema and
privileges on a disposable PostgreSQL, and the backup/apply/rollback scripts in five scenarios.
See [`evidence/portfolio/01-example-tests.md`](evidence/portfolio/01-example-tests.md).

## Continuous integration

A GitHub Actions workflow ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on every
push and pull request:

- unit tests of the MCP server example and the Kanban hook example (Python 3.10 and 3.12);
- syntax checks of all Python and YAML files, and `sh -n` + ShellCheck on the shell scripts.

It runs with read-only repository permissions, uses no secrets, no network services and no paid
APIs, and performs no deployment.

> **Scope:** the CI badge reflects **only the sanitized examples in this repository**. It does not
> test, build or deploy the production HERMES system, whose evidence is documented separately in
> [`evidence/historical/`](evidence/historical/).

## Repository contents

| Folder | Contents |
|---|---|
| [`docs/`](docs/) | 11 technical documents: agents, skills, orchestration, MCP, RAG, databases, infrastructure, security, cost control, status |
| [`diagrams/`](diagrams/) | Architecture in Mermaid with active/pending status |
| [`examples/`](examples/) | Sanitized, runnable examples: MCP servers, hybrid search SQL, hooks, RLS, configs, backup/rollback |
| [`evidence/`](evidence/) | Test reports: historical production tests and portfolio example tests, kept separate |
| [`.github/workflows/`](.github/workflows/) | CI for the portfolio examples (tests and syntax checks; no CD) |

This repository is a **technical portfolio**. It does not contain the full production code,
credentials, personal data or infrastructure identifiers; examples are adapted and simplified.

## Current limitations

- **Analysis quality is not yet measured.** The validation protocol is prepared but deferred; only
  5 outcomes were recorded, all positive, which is not a meaningful sample.
- **RAG usage is inconsistent.** The library works, but ORION queried it in only 2 of 5 recent
  analyses. A fix (direct tool exposure, per-analysis quota) is prepared; its application is
  **not confirmed**.
- **Execution trace** misreports RAG results in the final answer; a parser fix with tests is prepared,
  not applied.
- **Output-token limits** cannot be set through the framework configuration; worst-case reservation
  makes a low balance fail with HTTP 402. Mitigated by alerts, not eliminated.
- **Single VPS, no swap, memory peak near the limit**; no CI/CD for the production
  deployment (the CI above covers only the portfolio examples) and no off-site backups yet.
- **Market data** comes only from screenshots; no market-data feed integration.

Full status and roadmap: [`docs/11-status-and-roadmap.md`](docs/11-status-and-roadmap.md)

## Author

**Wallyson Bruno Torres Pereira**
Portfolio: [https://brunotorrespereira.github.io/](https://brunotorrespereira.github.io/)
