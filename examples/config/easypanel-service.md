# EasyPanel service specification (sanitized)

Origin: HERMES deployment plan. Values faithful; names generic.

| EasyPanel field | Value |
|---|---|
| Project | dedicated project (no existing project touched) |
| Service | App |
| Source | Docker image `nousresearch/hermes-agent:v0.22.6` |
| Deploy → Command | `exec /opt/hermes/docker/entrypoint-dispatch.sh gateway run` |
| Storage | **Volume** (managed) → `/opt/data` |
| Domains / Ports | none — delete the default domain EasyPanel creates |
| Environment | empty |
| Deploy → Replicas | 1 |
| Deploy → Zero Downtime | **off** |
| Resources | memory limit 1536 MB (reservation 256 MB), CPU 1.0 |
| User / Entrypoint | unchanged |

## The entrypoint gotcha

EasyPanel executes the *Command* field as `/bin/sh -c "<text>"` and **replaces the image
ENTRYPOINT**. A plain `gateway run` therefore fails with `gateway: not found`.

The image's dispatcher, when it is PID 1, execs the s6-overlay init, which converts `gateway run`
into `hermes gateway run` as the non-root user. Prefixing the full dispatcher path with `exec`
makes it replace the shell and become PID 1, preserving supervision. Without `exec` the service
runs, but logs `entrypoint is not PID 1` and loses s6 supervision.

## Post-deploy validation (read-only)

| Check | Expected |
|---|---|
| Replicas | 1/1, no restart loop |
| PID 1 | `/init` (s6-overlay) |
| Gateway user | `hermes`, not root |
| Version | 0.22.6 |
| Published ports | none |
| Limits | as configured |
| Data directory owner | UID 10000 |
| Other services | same replica counts as before |
