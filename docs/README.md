# HERMES — Technical Documentation

Technical documentation for **HERMES Trading Intelligence**, a multi-agent AI system built on the
open-source **Hermes Agent** framework (Nous Research). It produces on-demand study analyses of
two B3 futures contracts, the mini-index (**WIN**) and the mini-dollar (**WDO**), and **never
places orders**.

| # | Document | Contents |
|---|---|---|
| 01 | [Overview and technology stack](01-overview.md) | Purpose, scope, stack, native vs. custom |
| 02 | [Agents and SOULs](02-agents-and-souls.md) | HERMES, ATLAS, ORION, TITAN; SOUL design rules |
| 03 | [Skills](03-skills.md) | ORION's 13 technical-analysis skills |
| 04 | [Orchestration: Kanban and hooks](04-orchestration.md) | Task board, dispatch, custom lifecycle hooks |
| 05 | [MCP servers](05-mcp.md) | `trading_db` and `conhecimento_db` |
| 06 | [RAG knowledge library](06-rag.md) | Curation, ingestion, hybrid retrieval, validation |
| 07 | [Databases](07-databases.md) | SQLite, Supabase, PostgreSQL, pgvector |
| 08 | [Infrastructure](08-infrastructure.md) | Docker, VPS, EasyPanel, LLM providers |
| 09 | [Security](09-security.md) | Threat model and controls |
| 10 | [Cost control](10-cost-control.md) | Spend ceilings, measured costs, the HTTP 402 case |
| 11 | [Status and roadmap](11-status-and-roadmap.md) | What is active, partial, unconfirmed or pending |

Diagrams: [`../diagrams/architecture.md`](../diagrams/architecture.md).

## Conventions

- **[Native]**: a capability provided by Hermes Agent v0.22.6 and only *configured* by this
  project.
- **[Custom]**: code, instructions, schemas or procedures written for this project.
- Status labels: **Active**, **Partial**, **Implemented and tested**, **Not confirmed**,
  **Pending**, **Deferred**.
- Information state: **2026-12-21**.

## What is intentionally omitted

Credentials, API keys, IP addresses, hostnames, account balances, database role passwords,
file-system locations of secrets, task identifiers and personal data. Configuration values are
shown only when they explain a design decision.
