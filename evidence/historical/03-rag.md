# 03 — RAG (historical)

**Classification: implemented and tested. Application of P5-2: not confirmed.**

## 1. Infrastructure tests (2026-12-01)

| Stage | Recorded result |
|---|---|
| E3-0 read-only diagnosis | PostgreSQL 17.11; pgvector 0.8.2 available (not installed); database 11 MB; 8/60 connections; container 608 MiB / 1 GiB |
| E3-1 enable `vector` + verification | pgvector 0.8.2 installed in schema `extensions`; **0 failures**; analysis tables preserved (2 analyses, 0 outcomes at that time); the analysis-writer role has no access to the `vector` type (expected) |
| E3-2 schema, functions, roles | Verification script: **0 failures** — schema, tables, `vector(1024)`, RLS, permissions and reader login validated; forbidden actions attempted as the reader all failed as expected |
| E3-3 batch 1 ingestion | 26 documents, 370 excerpts, **0 errors**, 66,232 tokens, US$ 0.0002 |
| E3-3 batch 2 ingestion | 26 documents, 287 excerpts, **0 errors**, 53,921 tokens, US$ 0.0004 |
| Library total | **52 documents, 657 excerpts, 5,552 kB**; cumulative measured embedding cost **US$ 0.0006** |
| E3-4a MCP server install | **20/20** offline tests; permissions correct; `trading_db` unchanged |
| E3-4a live check | Lexical-only real queries returned **empty** results → defect found (next row) |
| Full-text diagnosis | `websearch_to_tsquery` ANDs all terms: "Dow" 3 hits, "Dow theory" 3, "Dow theory primary trend" **0**; "day trade" 3, a 5-word Portuguese query **0** |
| E3-4c full-text fix | Validation **0 failures** |
| E3-4b config | `conhecimento_db` only on ORION's profile; backup verified; other profiles confirmed without it |
| E3-5 SOUL update | Applied; backup verified |

## 2. Retrieval in the real flow

| Date | Context | Queries | Evidence |
|---|---|---|---|
| 2026-12-01 | Integrated test 2 | 1 | Hybrid query, response of 3,646 characters; ORION cited a retrieved author |
| 2026-12-01 → 12-16 | Real analyses (13 ORION sessions with tool calls) | **0** | D0: "0 sessions with a RAG query" since 12-01 |
| 2026-12-21, cut-off 11:05 | Real analysis | 1 | D1: query in the same parallel round as 3 skill reads; references cited a library document |
| 2026-12-21, cut-off 12:05 | Real analysis | 1 | D1: same pattern |

D1 summary after K2: **5 ORION runs completed, 2 with a RAG query.**

### Confirmation of a real response (P5-3-0, 2026-12-21, read-only)
The stored tool response of the 11:05 analysis: `ok = true`, mode `hibrida`, `total = 3`
excerpts (topics: Fibonacci retracement, an effectiveness study, moving-average crossover).

## 3. Why the library was not used for two weeks (recorded findings)

| Finding | Evidence |
|---|---|
| MCP tools hidden behind the framework's tool-search bridge | P5-0: ORION's prompt exposed 5 tools; `conhecimento_buscar` visible directly: **false**. P5-2-0: today 8 tools / 8,632 schema bytes; with tool search off, 6 tools / 7,241 bytes and the tool exposed directly |
| SOUL instruction "only if skills are not enough" | Text of the ORION SOUL in force until 12-18 |
| Cumulative query quota | P5-2-0: MCP process alive for **343 h** inside the gateway; 2 historical calls, 0 since the current process started → the "2 per analysis" counter was effectively **per gateway lifetime** |
| Topic coverage gaps (lexical only) | P5-0: 5 of 19 topics without any excerpt by text search (`rompimentos-pullbacks`, `price-action`, `multitimeframe`, `confluencia`, `win-wdo`); later analysis attributes part of this to the AND-query behaviour of that diagnostic |

## 4. Trace reporting defect

The Telegram execution-trace line for the 12-21 analysis said "no excerpt retrieved" although 3
excerpts were returned. Recorded cause: MCP results are persisted inside an
`untrusted_tool_result` envelope that the trace parser did not unwrap. A corrected parser is
prepared with 42 tests (the installed version fails 10 of them); **not applied** at the time of
the records. Retrieval itself was not affected.

## 5. P5-2 status (not confirmed)

| Record | Result |
|---|---|
| P5-2-0 v2 diagnosis (12-18) | Collection OK in all sections; nothing changed |
| P5-2 installation attempt 1 (12-18) | Exit 1 **before any change** — verification step lost its output (buffered line + timeout) |
| P5-2 installation attempt 2 (12-18) | Exit 1 **without changing anything** — verification waited on a discovery lock (~310 s) |
| Corrections | Both installer defects fixed in the package |
| Successful installation record | **None found** |
| Post-installation audit (R4 v5) | **No output recorded** |

RAG queries did occur on 12-21, but no record links them to a P5-2 installation. Until the audit
is run, P5-2 remains **not confirmed**.

## 6. Cost

Ingestion US$ 0.0006 for the whole library; per-query embedding ~30 tokens (negligible);
estimated extra context < 1% of an analysis.
