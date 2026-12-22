# 06 — Incidents, Installers and Rollback (historical)

Every production change used an installer with pre-conditions, verified backup, post-validation
and automatic rollback (exit 0 = applied; 1 = aborted before change; 3 = failed, rollback OK;
4 = rollback failed). The records below show those paths actually firing.

## 1. Installer outcomes

| Package | Date | Exit | What happened |
|---|---|---|---|
| K2 corrective package, attempt 1 | 2026-12-03 | **3** | Validation step read the root-only backup as the agent user → `PermissionError`. **Automatic rollback restored everything**; the R4 v3 audit then showed 0 alerts and the pre-K2 state |
| K2, attempt 2 | 2026-12-03 | not recorded | Fixed (that read-only comparison runs as root); applied — confirmed by later audits ("K2 and K3 applied") |
| K3-1 permission fix | 2026-12-03 | not recorded | Applied: data directory mode **700**, worker discovery (`identify`) OK, all 4 profiles served |
| K4 card limit v4 + credit alert | 2026-12-17 | **0** | 90 tests passed **before and after** installation inside the container; config diff was exactly the new hook key; new hook approved interactively (allowlist 4/4); resumed with no new run |
| P5-1 execution trace | 2026-12-18 | **0** | 32 tests before and after; hook approved |
| P5-2 RAG change, attempt 1 | 2026-12-18 | **1** | Aborted **before changing anything** (verification output lost) |
| P5-2, attempt 2 | 2026-12-18 | **1** | Aborted **without changing anything** (verification waited on a lock) |
| E5 toolsets + card-limit hook | 2026-11-29 | not recorded | Completed; validation 0 real alerts; hook consent given interactively; hook checks 0 failures |
| E3-5 installer (local simulation) | 2026-12-01 | — | Success; re-run aborted; forced failure rolled back |

No record of exit 4 (failed rollback) exists.

## 2. Incident: specialists unable to start (2026-12-03, K3)

| Item | Evidence (K3-0 read-only) |
|---|---|
| Symptom | Workers waited ~180 s and failed with `Gateway starting: deadline` (runs of 191 s and 185 s) |
| Gateway health | Healthy: all four profiles served by one process; no duplicate credentials; zero memory events |
| Root cause | Discovery refused the home directory: `unsafe_control_permissions: /opt/data has mode 0777` |
| Origin | The directory became 0777 between two container recreations; the agent image never sets that mode → external to the agent |
| K2 involvement | None |
| Fix | `chmod go-w` on the directory only; recorded result: mode 700, discovery OK for all profiles |
| Prevention | Audit alerts if the directory regains group/other write |
| Related | An earlier OOM kill during an ORION run under the 1 GiB limit; limit raised to 1.5 GiB; new container peak 947 MB at that time, 0 OOM since |

## 3. Incident: HTTP 402 with a positive balance (2026-12-16)

Timeline (UTC, D1 events):

| Time | Event |
|---|---|
| 20:54:34 | Coordinator creates ATLAS, ORION and TITAN cards |
| 20:54:37 → 20:55:14 | ATLAS completes (37 s) |
| 20:55:17 | ORION starts; first `vision_analyze` succeeds |
| 20:55:37 | ORION exits code 75: `HTTP 402 ... would exceed your available credits given your current in-flight requests` |
| 20:55:47 | Card marked `rate_limited`, re-queued without counting a failure; cooldown parks it |
| 20:55:47 → | `respawn_guarded` every dispatcher cycle (959 for this card) |
| 22:15:57 | Card blocked by the coordinator after the user asked for status |
| 22:40:24 | A new ATLAS card created for the same analysis; 402 on the first call, 0 tokens |
| 12-17 23:03 | Pending cards archived (K1 procedure: pause, consistent SQLite backup + integrity check, archive, validate) |

Findings: no overcharge (rejected calls unbilled); the coordinator was never notified because
`rate_limited` is not a wake event; one orphan card was created. Mitigations installed in K4 (credit
alert, batch-per-turn card limit). Real-world trigger of the credit alert: **not yet recorded**.

## 4. Incident: iteration-budget exhaustion (2026-12-03, K2-0)

| Card | Run 1 | Run 2 |
|---|---|---|
| ATLAS | `timed_out` after 71 s: "Iteration budget exhausted (12/12)"; sequence shows repeated blocked `kanban_show` attempts | Completed in 93 s |
| ORION | `timed_out` after 108 s: "Iteration budget exhausted (10/10)" | Completed in 72 s |

Cause recorded: cards created without `max_retries` were re-run, and workers spent turns trying to
read other cards. Fix (K2): `max_retries = 1` on every card and the single-round tool sequence in
SOULs. After K2: 0 cards without `max_retries = 1`; ORION runs complete in 3–5 model calls.

## 5. Backup discipline (D0, names omitted)

24 timestamped backup directories on the data volume, one per change stage (Nov 4 → Dec 3), each
created before the change it protects; listed by name only, never opened by the diagnostic because
some contain secrets.
