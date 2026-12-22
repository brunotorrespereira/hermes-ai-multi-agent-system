# Kanban control hooks

Hermes Agent runs **shell hooks** on tool calls (`pre_tool_call`, `post_tool_call`) and on
lifecycle events (`on_kanban_worker_exited`), passing a JSON payload on stdin. A `pre_tool_call`
hook blocks the call by exiting with code 2 and printing `{"action": "block", "message": ...}`;
the message is shown to the model. Hooks only run after the operator approves their exact
command in an interactive consent allowlist [Native].

The framework has no built-in limit on card creation or board reads, so HERMES adds its own
hooks [Custom]. Three are shown here.

| File | Event | What it enforces | On internal error |
|---|---|---|---|
| `card_limit.py` | `pre_tool_call` · `kanban_create` / `kanban_unblock` | Only the coordinator creates cards; ≤ 3 open; ≤ 9 per 20 min; an analysis starts only if all 3 cards fit; no unblocking | **Block** (fail closed) |
| `scope_guard.py` | `pre_tool_call` · `kanban_*`, `read_file`, `search_files` | A specialist reads only its own card and its parents; file reads only inside the skills directory | **Block** |
| `credit_alert.py` | `on_kanban_worker_exited` · `outcome=rate_limited` | Blocks the parked card and its not-yet-started siblings; the framework then sends a fixed Telegram notice. Zero AI calls | **No change** (observer) |
| `hooks_config.yaml` | — | How the hooks are wired per profile | — |
| `test_card_limit.py` | — | Tests against a temporary SQLite board | — |

## Key techniques

- **Read-only SQLite access** to the board (`file:...?mode=ro` URI) from limit and scope hooks.
- **Concurrency:** an exclusive `flock` serialises parallel `kanban_create` calls from one model
  turn; *reservations* account for cards approved but not yet inserted.
- **Batch per user turn:** the framework's `turn_id` (fixed once per user message) groups the
  three cards of one request, so a new analysis never starts without room for all three → no
  orphan cards.
- **Replicating framework semantics:** a `blocked` card can be auto-promoted back to `ready`
  unless the block is "sticky". The hook mirrors that rule so only truly inert cards stop counting.
- **Atomic state writes** (`write tmp` + `os.replace`).
- **Fail closed** for limits; **fail open** (do nothing) for observers.

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Paths | Fixed locations under the data volume; scripts root-owned, mode 555 | `HERMES_HOME`/env placeholders **[ADAPTED]** |
| Inert-card rule | Mirrors the sticky-block rule incl. `gave_up` payloads, and propagates to dependent `todo` cards | Last blocked/unblocked event + failure count; dependants propagated **[SIMPLIFIED]** |
| Own-card resolution (scope guard) | Env var, then session ↔ run admission event, then single running card of the profile | Env var only **[SIMPLIFIED]** |
| Credit alert | Also switches the card's notification subscription to notify-only and removes siblings' subscriptions | **[OMITTED]**; card blocking and sibling cancellation kept |
| Flow-control hook (wake-only subscriptions, board-read cap) and execution-trace hook | Installed | **[OMITTED]** (described in `docs/04-orchestration.md`) |
| Test suites | 53 + 37 + 42 tests | 7 tests for the card limit **[SIMPLIFIED]** |
| Board schema in tests | Real `kanban.db` schema | Minimal subset of tables/columns **[SIMPLIFIED]** |
