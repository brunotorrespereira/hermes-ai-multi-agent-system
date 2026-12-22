# 01 — Overview and Technology Stack

## Purpose

HERMES Trading Intelligence is a small team of AI agents that answers one kind of request: *"analyse
this WIN or WDO chart as of this time"*. The user sends a command and 1–3 chart screenshots via
Telegram; four agents collaborate to return a structured study plan (bias, entry region, trigger,
technical stop, two targets, invalidation, validity window, confidence) together with a risk
verdict.

### Scope rules (enforced by instructions and by configuration)

1. **Study only.** No order routing, no broker integration, no position sizing in currency.
2. **On demand only.** No monitoring loops, cron jobs, heartbeats or recurring tasks.
3. **WIN and WDO only.** Any other asset is refused by the coordinator.
4. **No look-ahead.** In replay mode, every agent works only with information available up to the
   declared cut-off time; the date can be anonymised so the model cannot recall the outcome.
5. **Bounded cost.** Every layer has a technical limit (see [10-cost-control](10-cost-control.md)).

### Operating modes

| Mode | Cut-off | Web research (ATLAS) | Typical use |
|---|---|---|---|
| `real` | now | allowed | live session |
| `simulador` | now | allowed | broker simulator on live data |
| `replay` | user-declared `HH:MM` | **disabled** | historical study without future information |

Request format:

```
/analise ativo=WIN tf=5min modo=replay corte=10:35 [data=anonima]
(+ 1–3 chart screenshots)
```

Outcomes are recorded later with a separate `/resultado` command, so a forecast is always stored
**before** its result is known.

## Technology stack

| Layer | Technology | Role in HERMES |
|---|---|---|
| Agent framework | **Hermes Agent v0.22.6** (Nous Research), Python | Agent loop, profiles, tools, Kanban, gateway, MCP client, hooks |
| Interface | **Telegram Bot API** (long polling) | Only user channel |
| LLM | **google/gemini-3.8-flash** via **OpenRouter** | Multimodal reasoning for all four agents (`reasoning: medium`) |
| Embeddings | **baai/bge-m3** via OpenRouter | 1024-dimension multilingual vectors (Portuguese and English) |
| Orchestration | Hermes **Kanban** | Task cards with dependencies between agents |
| Tool protocol | **MCP** (Model Context Protocol), stdio | Database access and knowledge retrieval |
| Local storage | **SQLite** | Sessions, messages, token usage, Kanban board |
| Managed database | **Supabase** (**PostgreSQL 17**) | Analysis history and outcomes |
| Vector search | **pgvector 0.8.2** + PostgreSQL full-text | RAG knowledge library |
| Container | **Docker** (official image, s6-overlay) | Isolated runtime |
| Orchestration UI | **EasyPanel** (Docker Swarm) | Service definition, volume, limits |
| Host | **VPS**, AlmaLinux 9, 2 vCPU, ~4 GB RAM | Shared host |
| Custom code | Python (`psycopg` 3), POSIX shell, SQL | MCP servers, hooks, ingestion, audits, installers |

## Native vs. custom

This is the most important distinction for reading the rest of the documentation. Hermes Agent is a
general-purpose framework; HERMES Trading Intelligence is a **configuration and extension** of it.

| Area | Native (Hermes Agent) | Custom (this project) |
|---|---|---|
| Agent runtime | Agent loop, tool calling, multimodal input, reasoning settings | — |
| Profiles | Isolated profiles with own config, SOUL, skills, sessions | Four profiles mapped to four personas |
| Instructions | `SOUL.md` loaded into every model call | All four SOULs, written and iterated for this domain |
| Skills | Skill format and loader (`SKILL.md` with front matter) | 13 technical-analysis skills for ORION |
| Toolsets | Built-in toolsets (`web`, `file`, `vision`, `kanban`, `memory`, …) and `disabled_toolsets` | Least-privilege toolset selection per agent |
| Telegram | Gateway platform adapter, user allowlist | Command format, response format |
| Kanban | Board, cards, parents, dispatcher, `max_in_progress`, retries, notifications | Card topology (3 cards, TITAN depends on both), dispatch settings |
| Hooks | Hook events (`pre_tool_call`, `post_tool_call`, `on_kanban_worker_exited`), consent allowlist, `fail_closed` | Five hook scripts: card limit, flow control, scope guard, credit alert, execution trace |
| MCP | MCP client, stdio transport, per-server tool filtering | Two MCP servers (`trading_db`, `conhecimento_db`) |
| RAG | — (none built in) | Entire pipeline: curation, ingestion, schema, hybrid search function, MCP tool |
| Databases | SQLite `state.db` / `kanban.db` | Supabase schemas, tables, roles, RLS policies, SQL functions |
| Deployment | Official Docker image, `hermes setup`, `hermes doctor` | EasyPanel service spec, pre-checks, validation and rollback scripts |
| Safety | Non-root container user, `.env` read protection, loop guardrails, turn limits | Scope rules, look-ahead protocol, untrusted-data rules, read-only audits |
| Cost | Turn limits, run budgets, loop caps | Measurement scripts, per-analysis cost tracking, 402 diagnosis and mitigation |

## Engineering method

The project was built in **small, individually authorised stages**. Each change followed the same
pattern:

1. **Read-only diagnosis** script producing a report.
2. **Proposal** document with alternatives and the chosen design.
3. **Local test suite** (no network, no AI calls) for any new code.
4. **Installer** with pre-conditions, verified backup, atomic swap, post-validation and
   **automatic rollback**.
5. **Read-only audit** script that recognises the new state and flags drift.

All findings about framework behaviour were verified against the Hermes Agent source code at the
pinned tag, not assumed from documentation.
