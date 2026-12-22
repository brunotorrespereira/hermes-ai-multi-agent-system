# 04 — Orchestration: Kanban and Hooks

## Kanban [Native]

Hermes Agent ships a task board stored in SQLite (`kanban.db`) and shared by all profiles of the
same home directory. Cards have an assignee profile, optional **parents** (dependencies), a status
lifecycle, a maximum runtime and retry counters. A dispatcher inside the gateway promotes cards whose
parents are done and spawns a worker for the assignee profile. When a card finishes, subscribed
sessions are notified and can be **woken up**.

### Configuration [Custom values]

| Setting | Value | Reason |
|---|---|---|
| `max_in_progress` | 1 | One specialist at a time: predictable memory use and a single in-flight LLM reservation |
| `max_in_progress_per_profile` | 1 | Same |
| `dispatch_interval_seconds` | 5 | Reduced dispatcher idle wait from ~107 s to ~4 s per hand-off |
| `max_retries` / `failure_limit` | 1 | One attempt; no repeated execution on timeouts or crashes |
| `auto_decompose`, `review_dispatch` | off | No automatic sub-tasks or review rounds |
| `max_runtime_seconds` per card | 300 | Set by HERMES when creating cards |
| Rate-limit cooldown | ~10 years | A card that hits a provider quota is parked, never retried automatically |
| `dispatch_profiles` | the three specialists | Allowlist of profiles that may run as workers |

### Card topology per analysis [Custom]

```
HERMES ──creates──> ATLAS ─┐
        └─creates──> ORION ─┴──> TITAN (parents: ATLAS, ORION) ──completion wakes──> HERMES
```

Exactly **three cards** per request. TITAN receives both parent summaries in its first message, so
no agent needs to read other cards.

## Hooks

Hermes Agent supports shell hooks on tool calls and on lifecycle events, with a matcher, a timeout,
`fail_closed` behaviour and an **interactive consent allowlist** (a hook only runs after the
operator approves its exact command) [Native]. The framework has no built-in limit on card creation
or on reading the board, so the project added five hook scripts [Custom]. All are root-owned and
read-only to the agent process.

| Hook | Event / matcher | Agents | Behaviour | On error |
|---|---|---|---|---|
| **Card limit** | `pre_tool_call` · `kanban_create` | HERMES (limit); specialists (deny) | Max 3 open cards; max 9 cards per 20 min; an analysis may only start if all 3 cards fit; concurrency serialised with a file lock and reservations; specialists can never create cards | Block |
| **Flow control** | `post_tool_call` · `kanban_create`; `pre_tool_call` · `kanban_show`/`kanban_list` | HERMES | Converts card subscriptions to wake-only (no chat noise); caps board reads to 3 per 20 min, ending polling loops | Post: default behaviour · Pre: block |
| **Scope guard** | `pre_tool_call` · `kanban_(show\|list\|attachments\|comment…)` | Specialists | A worker may read only its own card and its parents | Block |
| **Credit alert** | `on_kanban_worker_exited` · `outcome=rate_limited` | Dispatcher | Blocks the affected card, cancels not-yet-started siblings, and sends a fixed Telegram message distinguishing HTTP 402 (credit) from 429 (quota) — **without any AI call** | No change (card stays parked) |
| **Execution trace** | `pre_tool_call` · `kanban_complete` | TITAN | Reads `kanban.db` and `state.db` read-only and appends a system-generated line listing what actually ran: ATLAS searches, ORION images, skills, library queries and retrieved documents | Fail-open |

### Why hooks instead of instructions alone

Diagnostics showed instruction-only rules were not reliable: in one early test the coordinator
called `kanban_show` 58 times while "waiting" for specialists, consuming 72% of that analysis'
cost. Technical limits make the behaviour independent of model compliance. The **wake-up**
pattern (end the turn, be woken on completion) replaced polling entirely.

### Notable framework findings (verified in source code)

- A worker that exits with `rate_limited` does **not** wake the coordinator; without the credit
  alert hook the user would never be told an analysis stopped.
- `blocked` cards may be promoted back to `ready` unless the block is "sticky"; the card-limit hook
  replicates the framework's exact rule to decide which blocked cards still count as open.
- `turn_id` is fixed once per user message, which lets the card-limit hook treat the three cards of
  one request as a single batch and prevents orphan cards.

## Testing

Each hook has a local test suite running against temporary SQLite databases, with no network and
no AI calls (for example 53 tests for the card-limit hook and 37 for the credit alert, including
concurrency, corrupted state and CLI failures). Suites are executed inside the container before and
after installation.
