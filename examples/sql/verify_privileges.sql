-- =============================================================================================
-- Privilege verification — runs AS the writer role and ROLLS BACK everything.
-- Origin: HERMES permission test (a Python script using savepoints). [ADAPTED] to plain SQL.
-- Usage: psql "<dsn for app_writer>" -v ON_ERROR_STOP=0 -f verify_privileges.sql
-- Each "expected failure" must print ERROR: permission denied / violates check constraint.
-- =============================================================================================
begin;
select current_user as connected_as;

-- 1. Allowed: insert an analysis and read it back
insert into hermes.trading_analises (ativo, timeframe, modo, horario_corte, decisao_titan, resumo)
values ('WIN', '5min', 'replay', '10:35', 'REJEITADA', '{"test": true}')
returning id as test_analysis_id \gset
select id, ativo, modo from hermes.trading_analises where id = :test_analysis_id;

-- 2. Allowed: insert an outcome (append-only)
savepoint s;
insert into hermes.trading_resultados (analise_id, desfecho) values (:test_analysis_id, 'expirou');
release savepoint s;

-- 3. Expected failure: UPDATE (no privilege)
savepoint s;
update hermes.trading_analises set vies = 'alta' where id = :test_analysis_id;
rollback to savepoint s;

-- 4. Expected failure: DELETE (no privilege)
savepoint s;
delete from hermes.trading_analises where id = :test_analysis_id;
rollback to savepoint s;

-- 5. Expected failure: asset outside scope (CHECK constraint)
savepoint s;
insert into hermes.trading_analises (ativo, timeframe, modo, decisao_titan) values ('PETR4', '5min', 'real', 'REJEITADA');
rollback to savepoint s;

-- 6. Expected failure: DDL (no CREATE on schemas)
savepoint s;
create table hermes.x_test (id int);
rollback to savepoint s;
savepoint s;
create table public.x_test (id int);
rollback to savepoint s;

-- 7. Catalogue view of the effective privileges (expected: SELECT, INSERT only)
select t as table_name, p as privilege, has_table_privilege(current_user, 'hermes.' || t, p) as granted
from unnest(array['trading_analises', 'trading_resultados']) t,
     unnest(array['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE']) p
order by 1, 2;

rollback;   -- nothing written
