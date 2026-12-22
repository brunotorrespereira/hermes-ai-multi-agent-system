# HERMES — Architecture

> **Scope.** This document describes the real architecture of **HERMES Trading Intelligence**, a
> multi-agent AI system that produces on-demand **study analyses** of two B3 futures contracts:
> the mini-index (WIN) and the mini-dollar (WDO). It **never places orders** and has no broker
> integration.
>
> **Source.** Derived from the project's internal documentation (state as of **2026-12-21**).
> Hostnames, IP addresses, credentials, keys, file-system paths of secrets and account data are
> intentionally omitted.

## Legend

Every diagram uses the same color code:

| Style | Meaning |
|---|---|
| 🟩 **Active** (solid green) | Deployed and proven in real executions |
| 🟨 **Partial** (solid amber) | Deployed, but usage or validation is still incomplete |

Not confirmed items (e.g. P5-2) are listed in §8 and use the pending style.
| ⬜ **Pending** (dashed grey) | Planned, prepared or deferred; not running in production |

---

## 1. System context

```mermaid
flowchart LR
    user(["👤 User<br/>(single allowed Telegram ID)"])

    subgraph channel["Interface"]
        tg["Telegram Bot<br/>long polling, outbound only"]
    end

    subgraph runtime["HERMES runtime: Hermes Agent v0.22.6 (Docker)"]
        direction TB
        gw["Gateway<br/>one process serves 4 profiles"]
        hermes["HERMES<br/>coordinator"]
        kanban[("Kanban<br/>task board")]
        atlas["ATLAS<br/>macro and news"]
        orion["ORION<br/>technical analysis"]
        titan["TITAN<br/>risk management"]
        sqlite[("SQLite<br/>sessions, memory, board")]
    end

    subgraph llm["LLM layer"]
        openrouter["OpenRouter"]
        gemini["LLM: google/gemini-3.8-flash<br/>multimodal, reasoning"]
        embed["Embeddings: baai/bge-m3<br/>1024 dimensions"]
        aistudio["Google AI Studio<br/>fallback provider"]
    end

    subgraph data["Supabase project (managed PostgreSQL)"]
        pg[("PostgreSQL 17")]
        vec[("pgvector 0.8.2")]
    end

    user <--> tg <--> gw
    gw --> hermes
    hermes <--> kanban
    kanban <--> atlas & orion & titan
    gw -.-> sqlite
    kanban -.-> sqlite
    hermes & atlas & orion & titan --> openrouter --> gemini
    hermes -- "MCP: trading_db" --> pg
    orion -- "MCP: conhecimento_db (RAG)" --> vec
    orion -.-> embed
    embed -.- openrouter
    openrouter -. "not configured" .-> aistudio

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    classDef partial fill:#fff3bf,stroke:#e67700,color:#5c3d00
    classDef pending fill:#f1f3f5,stroke:#868e96,color:#495057,stroke-dasharray:5 5
    class user,tg,gw,hermes,kanban,atlas,orion,titan,sqlite,openrouter,gemini,pg active
    class vec,embed active
    class aistudio pending
```

**Description.** The user talks to the system only through **Telegram**. A single **Hermes Agent**
gateway (open-source agent framework by Nous Research) runs inside a Docker container and serves
four agent profiles. The **HERMES** coordinator never analyses the market itself: it validates the
request and splits the work into **Kanban** cards for three specialists. All agents call the
**LLM** through **OpenRouter**. Results are stored in **Supabase** (PostgreSQL) through a
narrow **MCP** tool, and ORION retrieves technical references through a separate **RAG** MCP
backed by **pgvector**. Local runtime state lives in **SQLite** inside the container volume.

---

## 2. Agents and responsibilities

```mermaid
flowchart TB
    hermes["<b>HERMES</b> · profile default<br/>validates scope (WIN/WDO only), records mode and cut-off time,<br/>creates up to 3 cards, consolidates the answer, stores it"]
    atlas["<b>ATLAS</b> · profile pesquisa<br/>macro context and news (Brazil and US)<br/>up to the cut-off time"]
    orion["<b>ORION</b> · profile engenharia<br/>chart reading from screenshots:<br/>trend, structure, levels, volume, indicators"]
    titan["<b>TITAN</b> · profile automacoes<br/>entry, stop, targets, risk-reward in points<br/>verdict: VIABLE FOR STUDY or REJECTED"]

    hermes -- "card 1" --> atlas
    hermes -- "card 2" --> orion
    atlas -- "parent summary" --> titan
    orion -- "parent summary" --> titan
    titan -- "completion wakes the coordinator" --> hermes

    subgraph tools["Tools per agent (least privilege)"]
        t1["HERMES: kanban, memory, MCP trading_db"]
        t2["ATLAS: web search (live modes only)"]
        t3["ORION: vision, read-only skills (13), MCP conhecimento_db"]
        t4["TITAN: kanban only"]
    end

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    class hermes,atlas,orion,titan,t1,t2,t3,t4 active
```

| Agent | Profile | Role | Key restrictions |
|---|---|---|---|
| **HERMES** | `default` | Coordinator and single writer to the analysis database | No delegation, no cron, no terminal |
| **ATLAS** | `pesquisa` | Macro and news research | Web disabled in replay mode (no future information) |
| **ORION** | `engenharia` | Technical analysis from chart images | No terminal, no code execution; reads only its own skills |
| **TITAN** | `automacoes` | Risk management and go/no-go verdict | No external tools; legacy integrations disabled |

Profile names are technical identifiers kept from an earlier phase; the personas exist only in each
agent's `SOUL.md` instructions.

---

## 3. Analysis flow (one request)

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant T as Telegram
    participant H as HERMES
    participant K as Kanban (SQLite)
    participant A as ATLAS
    participant O as ORION
    participant R as RAG (pgvector)
    participant X as TITAN
    participant L as LLM via OpenRouter
    participant DB as Supabase (PostgreSQL)

    U->>T: /analise asset=WIN tf=5min mode=replay cutoff=10:35 + screenshots
    T->>H: message (long polling)
    H->>L: validate scope and plan
    H->>K: create cards ATLAS, ORION, TITAN (TITAN depends on both)
    Note over K: max_in_progress = 1: one specialist at a time
    K->>A: dispatch card
    A->>L: macro reasoning (web only in live modes)
    A->>K: complete with summary
    K->>O: dispatch card
    O->>L: vision analysis of screenshots + skills
    O->>R: hybrid search (vector + full-text), at most k=3 excerpts
    R-->>O: cited excerpts (theory, never chart data)
    O->>K: complete with technical plan
    K->>X: dispatch card with both parent summaries
    X->>L: risk evaluation
    X->>K: complete with verdict
    K-->>H: wake coordinator
    H->>DB: MCP trading_db: register analysis (INSERT only)
    H->>T: consolidated answer + analysis id
    T->>U: bias, plan, invalidation, validity, confidence, TITAN verdict
```

**Description.** Each analysis is a fixed, bounded pipeline: at most **three cards**, executed
**sequentially**, with no automatic retries beyond one, no review rounds and no recurring jobs.
In **replay** mode the cut-off time travels with every card and agents must ignore anything after
it; the date can be anonymised so the model cannot "remember" the outcome. Outcomes are recorded
later, on demand, with a `/resultado` command.

Typical measured run: about **2–3 minutes** and **US$ 0.20–0.27** per analysis.

---

## 4. MCP and RAG

```mermaid
flowchart LR
    subgraph container["Hermes container"]
        hermes["HERMES"]
        orion["ORION"]
        mcp1["MCP stdio: trading_db<br/>3 fixed tools, no free SQL"]
        mcp2["MCP stdio: conhecimento_db<br/>1 tool: conhecimento_buscar"]
    end

    subgraph supa["Supabase · PostgreSQL 17"]
        direction TB
        subgraph s1["schema hermes"]
            ta[("trading_analises")]
            tr[("trading_resultados")]
        end
        subgraph s2["schema conhecimento"]
            docs[("documentos<br/>metadata and license")]
            chunks[("trechos<br/>text + tsvector + vector(1024)")]
            fn["buscar()<br/>SECURITY DEFINER<br/>hybrid search + RRF"]
        end
    end

    subgraph ingest["Offline ingestion (manual, outside the agents)"]
        cur["Curated sources<br/>public domain, CC BY-SA, official B3 specs"]
        ing["Ingestion script"]
    end

    emb["OpenRouter embeddings<br/>baai/bge-m3"]

    hermes --> mcp1
    mcp1 -- "INSERT / SELECT only" --> ta & tr
    orion --> mcp2
    mcp2 -- "1 query embedding" --> emb
    mcp2 -- "EXECUTE only" --> fn
    fn --> chunks
    chunks --> docs
    cur --> ing --> emb
    ing --> docs & chunks

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    class hermes,orion,mcp1,mcp2,ta,tr,docs,chunks,fn,cur,ing,emb active
```

**MCP (Model Context Protocol).** Both servers run as **local stdio processes** spawned by the
gateway: no network port, no extra container. Each uses its **own least-privilege database role**:

- `trading_db` (**coordinator only**): register an analysis, register a result, query (max 20
  rows). Parameterised queries on two fixed tables; no UPDATE or DELETE: results are appended as
  new rows. Row-Level Security enabled.
- `conhecimento_db` (**ORION only**, read-only): the role can only `EXECUTE` the search function;
  it has no access to the trading tables.

**RAG.** A curated library (**52 documents, 657 excerpts**: Dow theory, Wyckoff, Elliott,
Wikipedia definitions, official B3 contract specs) is stored with license metadata. Retrieval is
**hybrid**: pgvector cosine similarity + PostgreSQL full-text search, fused by *reciprocal rank
fusion*, filtered by topic, capped at **3 excerpts / ~2,400 characters**, one per document, each
returned with a citation. If embeddings fail, it falls back to full-text only; if the database is
unavailable, the analysis continues without RAG (fail-open for the analysis, fail-closed for data).

---

## 5. Data layer

```mermaid
flowchart TB
    subgraph local["Local state: SQLite on the Docker volume"]
        state[("state.db per profile<br/>sessions, messages, token usage")]
        kdb[("kanban.db shared<br/>cards, runs, events")]
        files["SOUL.md, skills, memory, config"]
    end

    subgraph cloud["Supabase (managed)"]
        pg[("PostgreSQL 17<br/>schema hermes: analyses and outcomes")]
        vec[("pgvector<br/>schema conhecimento: RAG library")]
    end

    gw["Hermes gateway"] --> state & kdb & files
    hooks["Read-only hooks<br/>card limit, credit alert, execution trace"] --> kdb & state
    gw -- "MCP" --> pg
    gw -- "MCP" --> vec

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    classDef partial fill:#fff3bf,stroke:#e67700,color:#5c3d00
    class state,kdb,files,gw,pg,vec active
    class hooks partial
```

| Store | Technology | Holds | Status |
|---|---|---|---|
| Agent runtime state | **SQLite** (`state.db`, one per profile) | Sessions, messages, token counts | 🟩 Active |
| Task board | **SQLite** (`kanban.db`, shared) | Cards, dependencies, runs, events | 🟩 Active |
| Analysis history | **Supabase / PostgreSQL** | Analyses and outcomes, RLS on | 🟩 Active |
| Knowledge library | **Supabase / PostgreSQL + pgvector** | Documents, excerpts, 1024-d vectors | 🟩 Implemented and tested |

SQLite is the Hermes Agent's native storage and runs in WAL mode, which is why the data directory is
a **named Docker volume** (not a bind mount). No vector index (HNSW) yet: at a few thousand excerpts,
exact search is fast and saves database memory.

---

## 6. Deployment

```mermaid
flowchart TB
    subgraph vps["VPS · AlmaLinux 9 · 2 vCPU · ~4 GB RAM"]
        subgraph ep["EasyPanel (Docker Swarm manager)"]
            subgraph proj["Isolated EasyPanel project"]
                app["App service: Hermes gateway<br/>image nousresearch/hermes-agent:v0.22.6<br/>1 replica · zero-downtime OFF<br/>memory limit 1.5 GB · 1 CPU"]
                vol[("Named volume<br/>all agent state and secrets")]
            end
            other["Other unrelated services<br/>(not integrated, not shown)"]
        end
    end

    tg["Telegram API"]
    or["OpenRouter API"]
    sb["Supabase"]

    app --- vol
    app -- "HTTPS outbound" --> tg & or & sb

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    classDef neutral fill:#ffffff,stroke:#adb5bd,color:#868e96
    class app,vol,tg,or,sb active
    class other neutral
```

**Docker.** The official image runs under an s6-overlay supervisor; the gateway runs as a
non-root user (UID 10000), with **no Docker socket**, so agents cannot reach the host or other
containers. Code is read-only; all state lives on one named volume.

**VPS.** A shared host running other, unrelated services. The HERMES project is isolated from them
and changes nothing outside its own service.

**EasyPanel.** Manages the service (image tag, command, volume, resource limits). Rules imposed by
the agent framework: exactly **one replica** and **zero-downtime off** (one gateway per data
directory; two gateways would also conflict on Telegram polling).

**Network exposure: none.** No published ports and no domain. Telegram uses long polling, so the
container only makes outbound HTTPS calls. The built-in API server is disabled.

Upgrade = change the image tag and redeploy. Rollback = previous tag + volume backup.

---

## 7. Cost and safety controls

```mermaid
flowchart LR
    req["Telegram request"] --> allow{"Allowed user?"}
    allow -- no --> deny["Denied"]
    allow -- yes --> scope{"WIN or WDO?"}
    scope -- no --> refuse["Refused by HERMES"]
    scope -- yes --> limit{"Open cards < 3?<br/>(pre-tool hook)"}
    limit -- no --> block["Blocked: analysis in progress"]
    limit -- yes --> run["Sequential pipeline<br/>turn limits per agent<br/>loop guardrails<br/>max 1 retry"]
    run --> credit{"OpenRouter credit OK?"}
    credit -- "402 / 429" --> alert["Card blocked + fixed Telegram alert<br/>(no AI call, no retry)"]
    credit -- yes --> done["Answer + database record"]

    classDef active fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    class req,allow,scope,limit,run,credit,done,deny,refuse,block,alert active
```

- **Spend ceiling:** prepaid OpenRouter balance with automatic top-up disabled; one key per agent
  for cost attribution (per-key credit limits were removed by an explicit operator decision).
- **No multiplication:** delegation/sub-agents disabled, max 3 cards, `max_in_progress: 1`,
  no auto-decomposition, no review dispatch.
- **No recurrence:** cron disabled, missed-job catch-up disabled, no heartbeat or monitoring loop.
- **Secrets:** entered only through the official setup wizard, stored only on the volume; the
  agents' file tools cannot read `.env` files, and specialists have no terminal.
- **Untrusted data:** database rows, web pages and RAG excerpts are treated as data, never as
  instructions (prompt-injection defence).

---

## 8. Component status

| Component | Status | Notes |
|---|---|---|
| HERMES, ATLAS, ORION, TITAN | 🟩 Active | Full analyses completed end to end and stored |
| Telegram (long polling) | 🟩 Active | Single allowed user; transient network errors recover automatically |
| Kanban (sequential dispatch) | 🟩 Active | 1 retry max; hard limit of 3 open cards |
| Credit-failure alert hook | 🟨 Partial | Installed and tested; not yet triggered by a real 402/429 |
| Execution trace in Telegram | 🟨 Partial | Active; fix for MCP result parsing prepared, not applied |
| LLM via OpenRouter (`gemini-3.8-flash`) | 🟩 Active | Prepaid balance (no auto top-up), one key per agent |
| Google AI Studio fallback | ⬜ Pending | Used only in an early phase; not configured today |
| MCP `trading_db` → PostgreSQL | 🟩 Active | Analyses and outcomes recorded |
| RAG (`conhecimento_db` + pgvector) | 🟩 Implemented and tested | 52 documents / 657 excerpts; hybrid retrieval validated (2026-12-01 test, 2026-12-21 real analysis) |
| P5-2 (direct RAG tool, mandatory query, per-card quota) | ⬜ Not confirmed | Prepared; application not recorded or audited |
| SQLite runtime state | 🟩 Active | Native to the agent framework |
| Docker / EasyPanel / VPS | 🟩 Active | Memory peak close to the limit is a known risk |
| Per-agent output-token limits | ⬜ Pending | Measured; deliberately deferred |
| Quality validation protocol (train/validation split, baselines) | ⬜ Pending | Tools prepared and tested locally; deferred |
| Metrics dashboards | ⬜ Pending | Planned after validation |
| Real market-data source (OHLC) | ⬜ Pending | Research stage; today input is chart screenshots |
| Restricted Supabase admin MCP | ⬜ Pending | Designed (scoped tokens), never enabled |
| TITAN financial risk parameters | ⬜ Pending | Risk is expressed in points until the user defines capital rules |
| CI/CD and off-site backups | ⬜ Pending | Not implemented |
