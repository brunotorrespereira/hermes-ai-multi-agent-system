# 01 — Integrated Tests and Performance (historical)

Scope: end-to-end analyses requested through Telegram on the production system, each running the
full pipeline HERMES → ATLAS → ORION → TITAN → database record.

## 1. Test timeline

| Date (UTC) | Test | Result | Source |
|---|---|---|---|
| 2026-11-30 | E7 controlled reactivation | Gateway restarted with dispatch paused; then resumed; 90 s observed with no activity; baseline: 24 cards (0 open), 41 runs | E7 stage log |
| 2026-11-30 | E8 attempt 1 | **Failed**: HTTP 402 `requested up to 65535 tokens, but can only afford 3294` (see report 02) | E8 stage log |
| 2026-11-30 | E8 audit (2 tests) | Coordinator made 58 `kanban_show`, 5 `kanban_list`, 6 `kanban_create`, hit 20/20 iterations; US$ 0.61 = 72% of cost (polling) | Flow-optimisation document |
| 2026-12-01 | **E8b** after optimisations O1–O5 | **Passed**: 3 cards, 4 runs, 1 coordinator wake-up, 1 `kanban_show`, 1 final answer, 1 database record; TITAN completed at 306 s; US$ 0.2643 | Phase-2 E0 audit |
| 2026-12-01 | TI-3 timing audit | Dispatcher waits: ATLAS 22 s, ORION 51 s, TITAN 34 s (107 s total); model calls HERMES 7, ATLAS 9, ORION 6, TITAN 5; no error lines | TI-3 |
| 2026-12-01 | **Integrated test 2** with T1 (dispatch every 5 s) | **Passed**: dispatcher wait 107 s → 4 s; time to TITAN 321 s → 196 s; analysis 260 s; US$ 0.2342; 1 RAG query; no errors | TI-2 v3 |
| 2026-12-03 | Two analyses after K2 package | **Failed**: specialists could not reach the gateway (root cause in report 06) | K3-0 |
| 2026-12-03 → 12-21 | Real analyses after K2 + K3 | 5 completed end-to-end, 1 interrupted by HTTP 402 (table below) | D0, D1 |

### E8b observations
- The ATLAS card ran twice: the first run ended without calling `kanban_complete`
  (`protocol_violation`), and the framework's separate retry budget for that case re-ran it. This
  led to the explicit "always finish with `kanban_complete`" rule in the SOULs.
- Optimisations O1–O5 behaved as designed: one wake-up, no polling, one final answer, one record.

## 2. Real analyses after K2 + K3 (D1 per-run collection)

Durations are the recorded run lengths. **Span** is *computed* from the first run's start to the
last run's end. **Specialist cost** is the *computed* sum of the three specialists' recorded
estimates (coordinator cost not included in D1).

| Analysis (date, cut-off) | ATLAS | ORION | TITAN | Span | Specialist cost | Outcome |
|---|---|---|---|---|---|---|
| 12-03, 16:45 | 34 s | 76 s | 42 s | 158 s | US$ 0.1258 | Completed, recorded |
| 12-04, 12:35 | 45 s | 88 s | 29 s | 169 s | US$ 0.1373 | Completed, recorded |
| 12-15, 14:35 | 34 s | 58 s | 31 s | 127 s | US$ 0.1066 | Completed, recorded |
| 12-16, 17:50 | 37 s | 30 s → HTTP 402 | not run | — | US$ 0.0432 | **Interrupted** (report 06) |
| 12-21, 11:05 | 36 s | 66 s | 30 s | 140 s | US$ 0.0992 | Completed |
| 12-21, 12:05 | 35 s | 69 s | 38 s | 144 s | US$ 0.1039 | Completed |

Documented totals including the coordinator: **US$ 0.265** (12-04) and **US$ 0.203** (12-15).

### Per-agent behaviour recorded in those runs

| Agent | Recorded tool sequence | Output size |
|---|---|---|
| ATLAS | 2–3 `web_search` (parallel) → `kanban_complete` | 689–1,032 characters |
| ORION | 1–2 `vision_analyze` → 3 skill reads (+1 library query on 12-21) in one parallel round → `kanban_complete` | 2,939–3,306 characters (limit 3,500) |
| TITAN | `kanban_complete` only | 114–150 characters, fixed one-line format |

- Every completed TITAN verdict in these five analyses was `VIAVEL / MODERADO`.
- Database totals at the R4 v4 audit (2026-12-17): **12 analyses, 5 outcomes**. A separate count
  in the general diagnosis: 8 `VIAVEL PARA ESTUDO`, 4 `REJEITADA`.
- All 19 cards created after K2 carried `max_retries = 1` (D0; confirmed by R4 v4: 0 cards without it).

## 3. Runtime resources (D0, 2026-12-17)

| Metric | Value |
|---|---|
| Host | 2 vCPU, 3.6 GB RAM (1.3 GB available), **no swap**, 75 GB free disk |
| Container limit | 1.5 GiB memory, 1 CPU, 1 replica, no published ports |
| Usage at collection | CPU 1.16%, memory 609 MiB (39.7%), 64 processes |
| Container uptime | ~2 weeks, restart count 0, `OOMKilled=false` |
| Memory peak (general diagnosis) | 1.575 GB of the 1.61 GB limit (~98%) — recorded risk |
| OOM kills | 3 before the limit was raised from 1 GiB (2026-12-03); 0 afterwards (R4 v4) |
| Data volume | 1.5 GB total, of which 938 MB cache, 19 MB logs, 6 MB sessions, 356 KB board |

## 4. What these tests do **not** show

- **Analysis quality is unmeasured.** The formal validation protocol (train/validation split,
  baselines, confidence intervals) was prepared but deferred; only 5 outcomes were recorded, all
  positive, which the project itself flags as recording bias.
- All five post-K2 analyses were in `real` mode on WIN; no replay-mode or WDO end-to-end run
  appears in the D1 window.
