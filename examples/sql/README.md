# SQL, RLS and permissions

Example of the HERMES analysis store on Supabase PostgreSQL: append-only tables guarded by CHECK
constraints, Row-Level Security, a least-privilege writer role, and a **privilege test that runs
inside a transaction and rolls back**.

| File | Purpose |
|---|---|
| `analyses_schema.sql` | Tables, constraints, indexes, `REVOKE ... FROM PUBLIC` |
| `roles_and_rls.sql` | Writer role, grants, RLS policies |
| `verify_privileges.sql` | Logs in as the writer and proves what it can and cannot do, then rolls back |

## Defence in depth for one write path

```
model ──► MCP tool schema ──► server-side validation ──► role privileges ──► RLS ──► CHECK constraints
          (enums, types)      (normalise, bounds)       (SELECT/INSERT)     (policies) (domain rules)
```

Any single layer failing still leaves the others. For example, even if the MCP server had a bug
allowing `UPDATE`, the role has no `UPDATE` privilege; even if a wrong asset slipped through, the
`CHECK (ativo in ('WIN','WDO'))` rejects it.

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Role name | Project-specific | `app_writer` **[ADAPTED]** |
| Execution | DDL and grants run by a Python installer that checks pre-conditions, counts columns/constraints and rolls back on any mismatch | Plain SQL with the same checks expressed as `DO` blocks **[ADAPTED]** |
| Role creation | Password generated on the server; only the SCRAM verifier is pasted in the dashboard; rotated after exposure | `LOGIN` without password shown; procedure described **[OMITTED]** |
| Pre-existing legacy tables | Verified untouched before/after | **[OMITTED]** |
| Columns | 17 + 7 | Same structure, all columns kept |

## Validation

All three files were executed against a local, disposable PostgreSQL 17 container with pgvector
(not the production database): the schema post-check passed, a re-run aborted without changes,
and `verify_privileges.sql` confirmed INSERT/SELECT allowed; UPDATE, DELETE, out-of-scope asset
and DDL rejected; nothing persisted.
