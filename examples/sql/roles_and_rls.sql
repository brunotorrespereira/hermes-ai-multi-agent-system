-- =============================================================================================
-- Least-privilege writer role + Row-Level Security — sanitized example
-- Origin: HERMES analysis writer role. [ADAPTED] role name -> app_writer.
-- =============================================================================================
begin;

-- [OMITTED] Password handling. Production: a random password is generated ON THE SERVER, stored
-- in a root-only file, and only its SCRAM-SHA-256 verifier is pasted into the SQL editor:
--   create role app_writer login password 'SCRAM-SHA-256$4096:...';
-- It was rotated after the verifier had been displayed once. Never commit passwords or verifiers.
create role app_writer login
  nosuperuser nocreatedb nocreaterole noinherit nobypassrls noreplication
  connection limit 3;

grant usage on schema hermes to app_writer;                    -- no CREATE on the schema
grant select, insert on hermes.trading_analises, hermes.trading_resultados to app_writer;
grant usage on sequence hermes.trading_analises_id_seq, hermes.trading_resultados_id_seq to app_writer;
-- Deliberately NOT granted: UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER.

-- RLS: Supabase exposes tables through its API roles, so RLS is on for every table.
alter table hermes.trading_analises   enable row level security;
alter table hermes.trading_resultados enable row level security;

create policy writer_select on hermes.trading_analises   for select to app_writer using (true);
create policy writer_insert on hermes.trading_analises   for insert to app_writer with check (true);
create policy writer_select on hermes.trading_resultados for select to app_writer using (true);
create policy writer_insert on hermes.trading_resultados for insert to app_writer with check (true);
-- No policy for anon/authenticated: with RLS on and no policy, they see nothing.

commit;
