# 08 — Infrastructure

## Installation decision

Hermes Agent can run natively (install script plus a systemd service) or from its official Docker
image. Docker via EasyPanel was chosen:

| Criterion | Native | Docker via EasyPanel (chosen) |
|---|---|---|
| Security | Agent terminal would run on the host, next to other services | Runs in a container as a non-root user, no Docker socket |
| Resource isolation | Only via systemd limits | Hard memory/CPU limits protect co-located services |
| Persistence | User home directory, manual backups | One named volume; image is stateless |
| Upgrade / rollback | Changes the host toolchain; hard rollback | Change the image tag; rollback = previous tag |
| Impact on existing services | Packages on the host | None: separate EasyPanel project |

## Docker [Native image, Custom configuration]

- Image `nousresearch/hermes-agent:v0.22.6`, pinned (no `latest`, `main` or release candidates).
- Debian-based; application code read-only; **all state on one volume** (config, SOULs, skills,
  sessions, memory, logs, SQLite databases, MCP servers).
- **s6-overlay** supervision: the entrypoint starts as root only to remap UID/GID and fix
  ownership, then runs services as user `hermes` (UID 10000). The gateway refuses to run as root.
- One gateway process serves all four profiles; MCP servers are its child processes.

### EasyPanel command gotcha

EasyPanel runs the *Command* field through `/bin/sh -c`, which **replaces the image entrypoint**.
A plain `gateway run` therefore failed. The fix was to call the image's dispatcher with `exec`, so
it becomes PID 1 and s6 supervision is preserved. Diagnosed on the first deployment and documented.

## EasyPanel service specification [Custom]

| Field | Value | Reason |
|---|---|---|
| Project | dedicated | No existing project is touched |
| Source | pinned Docker image | Reproducible |
| Storage | named volume | SQLite WAL, SELinux |
| Domains / ports | **none** (default domain removed) | No inbound exposure |
| Environment | empty | Secrets live only on the volume |
| Replicas | **1** | Framework rule: one gateway per data directory |
| Zero downtime | **off** | Two overlapping gateways would conflict on Telegram polling |
| Memory limit | 1.5 GB (raised from 1 GB after an OOM kill) | Host has no swap |
| CPU limit | 1.0 | Shared host |

## VPS

- AlmaLinux 9, 2 vCPU, ~4 GB RAM, no swap; Docker installed by EasyPanel; SELinux enforcing.
- Shared with other, unrelated services; HERMES is isolated from them and has no integration with
  them.
- Compatibility checks: SELinux (named volume, no bind mount), firewalld (no published ports),
  cgroup v2.

## Network

- **Telegram long polling**: the container only opens outbound HTTPS connections; no domain,
  certificate or open port.
- Outbound to OpenRouter and Supabase over HTTPS.
- The framework's built-in API server is **disabled** (without a toolset restriction it would expose
  every tool, including terminal).

## LLM providers [Native integration, Custom selection]

| Provider | Model | Use | Status |
|---|---|---|---|
| OpenRouter | `google/gemini-3.8-flash` | All four agents, `reasoning: medium`, multimodal | Active |
| OpenRouter | `baai/bge-m3` | RAG embeddings | Active |
| Google AI Studio | Gemini Flash family | Early-phase use; fallback chain designed | Not configured |

Each agent profile has its **own OpenRouter key**, so consumption is attributable per agent.

## Operations

- **Setup:** official `hermes setup` wizard; keys typed by the operator, never in chat or in the
  EasyPanel panel.
- **Validation:** `hermes config check`, `hermes doctor`, and a read-only validation script
  (replicas, PID 1, non-root user, version, no published ports, limits, volume ownership).
- **Upgrade:** change tag → redeploy → `hermes config migrate`.
- **Rollback:** stop service → previous tag → restore volume backup.
- **Changes:** pause the agent, back up, swap atomically, validate, resume; automatic rollback on
  failure.

## Known infrastructure risks

| Risk | Mitigation |
|---|---|
| Memory peak close to the container limit | `max_in_progress: 1`; limit raised once; monitored in audits |
| Single gateway = single point of failure | s6 restarts; one-replica rule is a framework constraint |
| No off-site backup or CI/CD | Pending (see [11-status-and-roadmap](11-status-and-roadmap.md)) |
| Chronic transient Telegram network errors | Recover automatically; tracked as log noise |
