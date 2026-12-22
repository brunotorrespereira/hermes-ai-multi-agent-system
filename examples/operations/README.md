# Backup, guarded change and rollback

Every production change in HERMES followed the same pattern. These templates reproduce it in a
generic form.

```
pre-conditions (nothing changed) ─► pause agent ─► verified backup ─► test new files in place
      │ fail: exit 1                                                        │ fail: resume, exit 1
      ▼                                                                     ▼
                       atomic swap ─► post-validation ─► resume ─► exit 0
                                          │ fail
                                          ▼
                              automatic rollback ─► exit 3  (rollback failed: exit 4, agent stays PAUSED)
```

| File | Purpose |
|---|---|
| `sqlite_backup.py` | Consistent backup of a live SQLite database (online backup API + `integrity_check`) |
| `backup.sh` | Timestamped, permission-restricted backup directory with a `SHA256SUMS` manifest |
| `apply_change.sh` | Guarded installer template: pre-conditions, pause, backup, test, atomic swap, validate, auto-rollback |
| `rollback.sh` | Idempotent restore from a verified backup |

## Exit-code contract (used by every production installer)

| Code | Meaning |
|---|---|
| 0 | Applied and validated |
| 1 | Aborted **before** changing anything |
| 3 | Failed after changing; automatic rollback succeeded |
| 4 | Rollback failed; agent left **paused** for manual inspection |

## Principles

- **Prove the starting state:** expected hashes of the files being replaced; no analysis in
  progress (0 open cards); no stale backup from a previous run.
- **Pause, don't stop:** the agent framework's pause flag stops dispatch while the gateway stays up.
- **Copy-then-swap:** new files are written next to the target and moved with `mv` (atomic on the
  same filesystem), with ownership and mode set before the move.
- **Snapshot what must NOT change** (other profiles' configs, SOULs, skills, MCP servers, board
  state) and compare after the change.
- **Validate without AI calls:** CLI checks (`config check`, `mcp test`, `hooks list`) and local
  test suites only — no paid model call is needed to know an install worked.
- **Idempotent rollback:** restoring an already-restored file is a no-op.

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Execution context | Run as root on the host, acting inside the container with `docker exec` (as root for owned files, as the agent user for CLI calls) | Commands wrapped in a single `run` function; container name from env **[ADAPTED]** |
| Pre-conditions | Hashes of every package file and installed file, hook allowlist counts, cooldown setting, board fingerprint | Hash + open-cards check **[SIMPLIFIED]** |
| Hook approval | Interactive operator approval step; refusal triggers rollback | **[OMITTED]** (comment) |
| Paths and backup names | Real | Placeholders **[ADAPTED]** |
