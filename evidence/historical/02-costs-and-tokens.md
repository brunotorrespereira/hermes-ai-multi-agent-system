# 02 — Costs and Tokens (historical)

All model calls go to `google/gemini-3.8-flash` through OpenRouter with reasoning effort `medium`.
"Estimated" values come from the agent framework's `state.db`; "provider" values come from the
OpenRouter key metadata read by the R4 v4 audit.

## 1. Cost per analysis

| Test | Total | Breakdown | Source |
|---|---|---|---|
| E8 audit (before O1–O5) | — | Coordinator alone US$ 0.61 across 2 tests (72% of cost, polling) | Flow-optimisation document |
| **E8b** (after O1–O5) | **US$ 0.2643** | HERMES 0.0618 · ATLAS 0.0968 (two runs) · ORION 0.0395 · TITAN 0.0662 | Phase-2 E0 audit |
| Integrated test 2 (T1) | **US$ 0.2342** | — | TI-2 v3 |
| Real analysis 12-04 | **US$ 0.265** | Specialists 0.1373 (computed from D1) | Consolidation document, D1 |
| Real analysis 12-15 | **US$ 0.203** | Specialists 0.1066 (computed from D1) | Consolidation document, D1 |
| Real analyses 12-21 | — | Specialists 0.0992 and 0.1039 (computed from D1) | D1 |

Recorded share of the coordinator: about **45–50%** of each analysis.

## 2. Token distribution per specialist run (D1, post-K2)

| Agent | Input tokens | Output tokens | of which reasoning | Estimated cost per run |
|---|---|---|---|---|
| ATLAS | 16,556–26,286 | 1,779–2,216 | 1,441–1,820 | US$ 0.023–0.033 |
| ORION | 21,327–35,171 | 6,135–10,445 | 4,267–8,239 | US$ 0.048–0.077 |
| TITAN | 14,273–20,130 | 3,145–5,370 | 2,340–4,499 | US$ 0.026–0.039 |

## 3. Output-token measurement (P4-0, trading phase since 2026-11-30)

| Agent | Model calls | Output tokens | Reasoning | Reasoning share | Largest session output | Estimated US$ |
|---|---|---|---|---|---|---|
| HERMES | 216 | 122,191 | 97,927 | 80% | 24,692 | 2.1960 |
| ATLAS | 128 | 54,462 | 42,502 | 78% | 4,609 | 0.9266 |
| ORION | 87 | 112,304 | 88,631 | 79% | 11,051 | 1.0149 |
| TITAN | 52 | 84,975 | 71,342 | 84% | 11,066 | 0.6594 |

- Auxiliary title generation: 11 calls, US$ 0.0044.
- **No response ended with `finish_reason = length`** in any agent (no truncation).
- After K2/K3, the largest session outputs dropped to HERMES 9,692 · ATLAS 2,848 · ORION 10,445 ·
  TITAN 5,370 tokens.
- Proposed per-agent output limits derived from these measurements (2.5× headroom, min 8,192):
  HERMES 9,216 · ATLAS 8,192 · ORION 26,624 · TITAN 14,336. **Not applied** (decision deferred).

## 4. Spending ceiling

- Each agent uses its own provider key. Per-key credit limits were removed by an operator decision;
  the R4 v4 audit confirmed that the ceiling is the prepaid account balance, with automatic top-up
  kept off.
- Cumulative account spend is intentionally not reproduced in this portfolio; per-analysis costs
  above are the representative figures.

## 5. The HTTP 402 case

| Record | Evidence |
|---|---|
| E8 attempt 1 (11-30) | `You requested up to 65535 tokens, but can only afford 3294` |
| 12-16 ORION run | Exit code 75 after 30 s: `HTTP 402: This request would exceed your available credits given your current in-flight requests` |
| 12-16 ATLAS run | Same 402 on the first call, **0 tokens, US$ 0** (rejected calls are not billed) |
| Root cause (source-code analysis) | The framework raises every Gemini call's output limit to 65,535 tokens when reasoning is on; the provider reserves the worst-case cost of each in-flight call against the balance |
| Side effect | The parked card generated one `respawn_guarded` event every dispatcher cycle: **18,676** events in D0; **17,483** for a single card in D1 — no cost, but board growth |
| Mitigation applied (K4, 12-17) | Credit-alert hook: blocks the card and notifies Telegram with no AI call. Installed and tested; **not yet triggered by a real 402** at the time of the records |

## 6. Cost controls verified by audit (R4 v4)

`max_in_progress = 1`, `failure_limit = 1`, rate-limit cooldown ~10 years, background memory review
off, Telegram interim messages off, no cron, turn limits per agent (HERMES 8, ATLAS 12, ORION 10,
TITAN 8), web-search caps (3 / 6 / 1 / 1), all checked `ok` with **0 alerts**.
