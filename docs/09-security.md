# 09 — Security

## Threat model

| Threat | Example |
|---|---|
| Unauthorised use | Someone else messaging the bot |
| Prompt injection | Instructions embedded in a chart image, a web page, a library excerpt or a card |
| Tool abuse | An agent running shell commands, reading secrets or writing to the database freely |
| Runaway execution | Loops, retries or fan-out multiplying cost |
| Financial harm | The system being used, or misread, as a trading signal or order router |
| Data leakage | Secrets in Git, chat or logs |
| Host compromise | An agent affecting the VPS or co-located services |

## Controls

### Access

- Telegram **user allowlist** with a single user ID [Native]. Without it the framework denies
  everyone; the "allow all users" flag is never used.
- No inbound network exposure: long polling, no domain, no ports, API server disabled.

### Least privilege per agent

- Toolsets reduced per role (see [02-agents-and-souls](02-agents-and-souls.md)). **No agent has
  terminal, code execution, browser, delegation or cron.**
- File writes restricted to a per-profile workspace through the framework's safe-root setting
  [Native]; ORION's file reads are limited to its skills by instruction and to read-only files by
  ownership.
- Scope-guard hook: specialists can read only their own card and its parents [Custom].
- Only the coordinator can create cards, and only within the card-limit rules [Custom].

### Secrets

- Entered by the operator through the official setup wizard; stored only on the container volume.
- The framework blocks agents from reading `.env` files in any path [Native, verified in source].
- MCP credentials in separate root-owned files readable only by the gateway group.
- Database passwords generated on the server; only SCRAM verifiers reach the database dashboard;
  rotated after any exposure.
- Never committed to Git; repository contains only `.env.example` files with variable names.

### Database

- One least-privilege role per MCP server; no free SQL; parameterised queries; append-only analysis
  history; RLS on every table; `SECURITY DEFINER` functions with fixed `search_path`; `EXECUTE`
  revoked from public roles; connection limits and statement timeouts.

### Prompt injection

- Every SOUL states that its rules come only from itself; content from images, pages, cards and the
  database is data.
- MCP results are wrapped by the framework in an untrusted-result envelope [Native].
- RAG excerpts are length-limited and labelled as reference material.

### Container and host

- Non-root user (UID 10000), no Docker socket, read-only application code, memory and CPU limits,
  separate EasyPanel project.

### Hooks

- Hooks require **interactive operator consent** per exact command; automatic acceptance is not
  enabled [Native].
- Hook scripts are root-owned and not writable by the agent; limit and scope hooks **fail closed**.

### Financial safety

- No order tools and no broker integration exist in the system.
- TITAN works in points only and labels its output "study only; no definitive risk approval".
- Every final message ends with "your decision; study only, no order executed".
- Replay protocol prevents look-ahead bias; analysis quality is not claimed until a formal
  validation (train/validation split, baselines) is run.

### Change management

- No action on the VPS, EasyPanel or Supabase without explicit authorisation, stage by stage.
- Every change has a verified backup, post-validation and automatic rollback.
- Read-only audit scripts check hashes of installed SOULs, hooks and MCP servers, permissions,
  hook approvals, toolsets and the absence of alternative execution paths (terminal, code,
  delegation, legacy integrations).

## Residual risks

| Risk | Status |
|---|---|
| Profiles are not a sandbox: one profile's file tool could read another profile's non-secret files | Accepted; `.env` reads are blocked and specialists have no terminal |
| A legacy integration server definition remains in TITAN's config, disabled | Accepted; audited every run |
| LLM may misread a chart | Mitigated by the golden rule and `(obs)`/`(calc)` tagging; measured only by the pending validation |
