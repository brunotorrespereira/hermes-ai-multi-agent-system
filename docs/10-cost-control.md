# 10 — Cost Control

## Principle

Every source of LLM spend has a **technical** limit, not only an instruction. Cost is measured from
the runtime databases after each change.

## Layers

| Layer | Mechanism | Type |
|---|---|---|
| Ceiling | Prepaid OpenRouter balance with automatic top-up disabled; separate key per agent for attribution | Provider |
| Request fan-out | Max 3 cards per analysis; card-limit hook (3 open, 9 per 20 min) | [Custom] hook |
| Concurrency | `max_in_progress: 1` (one specialist at a time) | [Native] setting |
| Retries | `max_retries: 1`, `failure_limit: 1`, ~10-year cooldown on rate-limited cards | [Native] settings |
| Turns | `agent.max_turns` per profile (HERMES 8, ORION 10, …); run budgets | [Native] settings |
| Loops | Tool-loop guardrails with hard stop; low web-search cap | [Native] settings |
| Polling | Flow-control hook caps the coordinator's board reads | [Custom] hook |
| Multiplication | Delegation and sub-agents disabled | [Native] setting |
| Recurrence | Cron disabled, missed-job catch-up disabled | [Native] settings |
| Background work | Background memory review disabled (it forked a ~30k-token review every 10 turns) | [Native] setting |
| Prompt size | Short SOULs, minimal toolsets, skills loaded on demand, compact hand-off summaries | [Custom] design |
| Telegram noise | Tool-progress and interim messages disabled | [Native] setting |

## Measured cost

| Metric | Value |
|---|---|
| Cost per complete analysis | **US$ 0.20–0.27** |
| Duration per analysis | ~2–3 min |
| Share of HERMES in a typical analysis | ~45–50% |
| RAG overhead | < 1% per analysis |
| Library ingestion (52 documents) | < US$ 0.001 |

Output-token measurement per agent (phase totals) showed that **~80% of output tokens are
reasoning tokens** in all four agents, and no call ever ended by hitting the length limit.

### Optimisation results

| Change | Effect |
|---|---|
| Wake-up pattern instead of polling | Coordinator stopped issuing dozens of board reads per analysis |
| Dispatcher interval 5 s | Hand-off wait ~107 s → ~4 s |
| `max_retries: 1` on every card | No repeated executions on timeouts or crashes |
| Background memory review off | Removed periodic ~30k-token forks |
| Compact TITAN summary | Smaller final context for the coordinator |

## Case study: HTTP 402 with a positive balance

**Symptom.** Analyses stopped with HTTP 402 although the account still had a small positive
balance.

**Root cause (verified in the framework source).** OpenRouter reserves the **maximum possible cost**
of each request before running it and rejects it when the sum of in-flight reservations exceeds the
balance. For Gemini with reasoning enabled, Hermes Agent v0.22.6 raises every call's output limit to
**65,535 tokens**, so each call reserved the price of 65k output tokens plus its input (including
images). With a low balance, image-heavy calls failed first. The framework auto-recovers only from
the other 402 variant ("can only afford N tokens"); the `in_flight_budget` variant was treated as
non-retryable and parked the card.

**Impact.** No overcharge: rejected calls were not billed. But the analysis stopped silently,
because a rate-limited worker does not wake the coordinator.

**Mitigations.**
1. Keep a safety balance on the account (operator action).
2. **Credit-alert hook** [Custom]: on a rate-limited exit it blocks the card, cancels siblings that
   have not started, and sends a fixed Telegram message — with zero AI calls, so it works even with
   no balance left.
3. Card-limit hook v4: an analysis only starts if all three cards fit, so a failure cannot leave
   orphan cards blocking future requests.
4. Per-agent `max_tokens` limits: **measured and deliberately deferred** (proposed values: ATLAS 8k,
   TITAN 24k, HERMES 16k, ORION 26k).

## Pending

- Per-agent output-token limits (deferred decision).
- Cost per analysis stored as a first-class metric in the database (planned with the metrics
  stage).
