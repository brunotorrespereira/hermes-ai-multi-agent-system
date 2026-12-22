# 07 — Test-Suite Register (historical)

Offline suites written for the project: no network, no AI calls, temporary databases. Results as
recorded in the stage logs. "In container" means executed with the agent's own Python inside the
production container before (and, where stated, after) installation.

| Component | Suite size | Recorded result | Where |
|---|---|---|---|
| Card-limit hook, first version (E5-5) | 8 tests + concurrency check | All passed; **8 simultaneous calls → 3 allowed** | Recorded at installation (E5-5a) |
| Flow-control hook (O1/O3) | 21 local cases + post-install validation | Stages completed; validation **0 failures**, 8/8 hooks approved | Temporary board, then production config |
| L9 window change | 12 + 21 tests | Suites written to run before and after the swap; **result output not recorded** (L9 constants later confirmed in production by R4 v4) | In container |
| Scope-guard hook (P1) | 18 tests | 0 failures | Local |
| K2 package | 3 suites (limit, flow, scope) | Installed versions reproduced the production failures; per-suite counts **not recorded**; install attempt 1 rolled back for an unrelated validation defect | Local / in container |
| **K4 card limit v4** | **53** | 53/53 before and after | In container |
| **K4 credit alert** | **37** | 37/37 before and after | In container |
| P5-1 execution trace | 32 | Passed before and after | In container |
| P5-3 trace parser (prepared) | 42 | New version passes; installed P5-1 version **fails 10** (reproduces the envelope defect) | Local; **not applied** |
| P5-2 knowledge server (prepared) | 20 | Installed server **fails 9** (reproduces the cumulative-quota defect) | Local; application **not confirmed** |
| `trading_db` MCP server (E6-8b) | 9 | 9/9 | In container |
| `conhecimento_db` MCP server (E3-4a) | 20 | 20/20 | In container |
| Knowledge schema verification (E3-2c) | catalogue + forbidden-action checks | 0 failures | Live database, read-only / rolled back |
| Full-text fix validation (E3-4c) | problem, approved, filter and empty cases | 0 failures | Live database, no embeddings |
| Writer privileges (E6-7) | login + allowed/forbidden actions | 0 failures, rolled back | Live database |
| Validation tooling (E4, deferred) | 15 | 0 failures | Local only; never installed |

## Recorded limitations of this register

- The E3-2 SQL could not be tested on a local PostgreSQL in that session (container execution was
  blocked); it was reviewed manually and then verified on the live database by the E3-2c script.
- Suites validate hooks and servers, not model behaviour; model behaviour is evidenced only by the
  integrated tests in report 01.
