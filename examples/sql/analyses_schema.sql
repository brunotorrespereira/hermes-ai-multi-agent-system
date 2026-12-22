-- =============================================================================================
-- Analysis store (append-only) — sanitized example
-- Origin: HERMES analysis tables on Supabase PostgreSQL 17. Structure faithful to production.
-- Run in ONE transaction; it aborts if the tables already exist.
-- =============================================================================================
begin;
set local lock_timeout = '5s';
set local statement_timeout = '30s';

do $$ begin
  if exists (select 1 from information_schema.tables
             where table_schema = 'hermes' and table_name in ('trading_analises', 'trading_resultados')) then
    raise exception 'ABORTED: tables already exist (nothing changed)';
  end if;
end $$;

create schema if not exists hermes;

create table hermes.trading_analises (
  id               bigint generated always as identity primary key,
  criado_em        timestamptz not null default now(),
  ativo            text not null check (ativo in ('WIN', 'WDO')),               -- scope enforced in the DB
  timeframe        text not null check (length(timeframe) between 1 and 10),
  modo             text not null check (modo in ('real', 'simulador', 'replay')),
  horario_corte    text check (horario_corte ~ '^[0-2][0-9]:[0-5][0-9]$'),      -- replay cut-off HH:MM
  data_anonimizada boolean not null default false,
  vies             text check (vies in ('alta', 'baixa', 'neutro')),
  entrada numeric, stop numeric, alvo1 numeric, alvo2 numeric,
  risco_retorno    numeric check (risco_retorno is null or risco_retorno >= 0),
  validade         text check (length(validade) <= 40),
  confianca        text check (confianca in ('alta', 'media', 'baixa')),
  decisao_titan    text not null check (decisao_titan in ('VIAVEL PARA ESTUDO', 'REJEITADA')),
  resumo           jsonb not null default '{}'::jsonb check (pg_column_size(resumo) <= 16000)
);

create table hermes.trading_resultados (
  id            bigint generated always as identity primary key,
  analise_id    bigint not null references hermes.trading_analises(id),
  registrado_em timestamptz not null default now(),
  desfecho      text not null check (desfecho in ('alvo1', 'alvo2', 'stop', 'expirou', 'nao_acionada')),
  mfe_pontos    numeric,   -- maximum favourable excursion, in points
  mae_pontos    numeric,   -- maximum adverse excursion, in points
  observacao    text check (length(observacao) <= 500)
);

create index trading_analises_criado_idx    on hermes.trading_analises (criado_em desc);
create index trading_resultados_analise_idx on hermes.trading_resultados (analise_id);

revoke all on hermes.trading_analises, hermes.trading_resultados from public;

-- Post-check inside the same transaction: if anything differs, the whole DDL is rolled back.
do $$
declare n_cols_a int; n_cols_r int; n_checks int;
begin
  select count(*) into n_cols_a from information_schema.columns
   where table_schema = 'hermes' and table_name = 'trading_analises';
  select count(*) into n_cols_r from information_schema.columns
   where table_schema = 'hermes' and table_name = 'trading_resultados';
  select count(*) into n_checks from pg_constraint
   where conrelid in ('hermes.trading_analises'::regclass, 'hermes.trading_resultados'::regclass)
     and contype = 'c';
  if n_cols_a <> 17 or n_cols_r <> 7 or n_checks <> 12 then
    raise exception 'ABORTED: unexpected structure (% / % columns, % checks)', n_cols_a, n_cols_r, n_checks;
  end if;
end $$;

commit;
