# 05 — Security and Configuration Audit (historical)

Primary source: **R4 v4** read-only audit (2026-12-17) — result **0 alerts** in container,
database and provider sections — complemented by the **D0** diagnosis.

## 1. Exposure and isolation

| Control | Evidence | Source |
|---|---|---|
| No published ports | Service and container: published ports empty | D0 |
| API server disabled | `platforms.api_server.enabled = False`; not among platforms | D0, R4 v4 |
| No Docker socket in the container | "socket do Docker montado: não" / "sem socket do Docker" | D0, R4 v4 |
| One replica, stop-first updates | `replicas=1`, `update order=stop-first` | D0 |
| Resource limits | 1.5 GiB memory, 1 CPU; reservation 256 MiB | D0 |
| Data directory permissions | `/opt/data` mode **700**, owner `hermes` | D0, R4 v4 |
| Secrets not printed | `.env` files listed by **variable names only**; MCP credential files "content not read" | D0, R4 v4 |

## 2. Least privilege per agent (R4 v4)

| Profile | Active tools | Execution paths | Turns / budget | Web-search cap |
|---|---|---|---|---|
| HERMES | `kanban`, `memory` (+ MCP) | disabled; kanban preserved | 8 / 300 s | 3 |
| ATLAS | `file`, `web` | disabled | 12 / 240 s | 6 |
| ORION | `file`, `vision` (+ MCP) | disabled | 10 / 240 s | 1 |
| TITAN | none (kanban as worker) | disabled | 8 / 180 s | 1 |

All four: no cron, no goal/loop/heartbeat, reasoning `medium`, `hard_stop = True`. ATLAS and
ORION configs also carry a manual-approval deny list for container, service-manager, remote-shell,
deployment-panel, `.env` and `git push` command patterns (D0).

## 3. Hooks (R4 v4)

| Profile | Hooks | Approved in allowlist | Auto-accept |
|---|---|---|---|
| HERMES | credit alert, wake-only, board-read cap, card limit | **4 of 4** | off |
| ATLAS | completion, scope guard, deny-create | **3 of 3** | off |
| ORION | completion, scope guard, deny-create | **3 of 3** | off |
| TITAN | scope guard, deny-create | **2 of 2** | off |

- Limit and scope hooks configured `fail_closed`.
- Hook scripts root:root mode 555; hook state directory owned by the agent user, mode 700.
- Card-limit constants verified: 3 open, 9 per 20 min, reservations 600 s, batch 300 s; board reads
  3 per 20 min.
- 13 ORION skills read-only.

## 4. Board state at audit time (R4 v4)

| Check | Result |
|---|---|
| Live open cards | 0 |
| Cards created after K2 without `max_retries = 1` | 0 |
| Cumulative OOM kills in container | 0 |
| Wake subscriptions on open cards | 0 |
| `respawn_guarded` events in last 24 h | 16,523 (info: parked card from the 12-16 incident; expected to stop with K4) |

## 5. Provider keys (R4 v4)

All four keys: **no individual limit** (operator decision); ceiling = account balance with
automatic top-up to be kept off. Keys are separate per agent.

## 6. Legacy integration preservation (D0)

Three integrity manifests of an archived integration were re-verified: **intact ×3**. The
corresponding MCP server definition on TITAN is `enabled: false`.

## 7. Recorded security-relevant findings

| Finding | Status in records |
|---|---|
| Data directory changed to 0777 outside the agent (volume recreation) broke worker ↔ gateway discovery | Fixed to restrictive mode (K3-1); audit now alerts on group/other write |
| Agent file tool could read other profiles' non-secret files (profiles are not sandboxes) | Accepted; `.env` reads blocked by the framework (verified in source) |
| Coordinator memory file outdated (earlier phase) and injected in every session | Recorded in the general diagnosis; not a credential issue |
| Specialists opened cards of past analyses ("recent work" context) | Mitigated by the scope-guard hook (P1/K2); audits show `[BLOQUEIO:kanban_show]` events where it fired (K2-0) |
