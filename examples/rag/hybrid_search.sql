-- =============================================================================================
-- Hybrid search: pgvector (cosine) + PostgreSQL full-text, fused by Reciprocal Rank Fusion
-- Origin: HERMES knowledge search function, CORRECTED full-text version. Sanitized example.
-- [ADAPTED] schema/role names. Logic, thresholds and limits faithful to production.
-- =============================================================================================
begin;
set local role kb_owner;

create or replace function kb.buscar(
  p_consulta text,
  p_vetor    text    default null,   -- '[...1024 floats...]' from bge-m3; NULL = lexical branch only
  p_topicos  text[]  default null,
  p_k        int     default 3,
  p_dist_max real    default 0.60    -- maximum cosine distance accepted in the semantic branch
) returns table (trecho_id bigint, autor text, ano int, secao text, licenca text, tipo text,
                 url text, texto text, score real)
language plpgsql stable
security definer                         -- runs with kb_owner rights; the caller only needs EXECUTE
set search_path = pg_catalog, extensions -- fixed search_path: no object hijacking via the caller's path
as $$
declare
  v      extensions.vector(1024);
  lex_en text[];
  lex_pt text[];
  min_en int;
  min_pt int;
begin
  -- Defensive validation inside the database, independent of the MCP server
  if p_consulta is null or char_length(p_consulta) not between 3 and 300 then
    raise exception 'query must have 3 to 300 characters';
  end if;
  if p_k is null or p_k not between 1 and 3 then raise exception 'k must be 1..3'; end if;
  if p_topicos is not null and cardinality(p_topicos) > 5 then raise exception 'at most 5 topics'; end if;
  if p_vetor is not null then v := p_vetor::extensions.vector(1024); end if;

  -- Normalised lexemes (stopwords removed) of the query in each language
  lex_en := coalesce(tsvector_to_array(to_tsvector('english',    p_consulta)), '{}');
  lex_pt := coalesce(tsvector_to_array(to_tsvector('portuguese', p_consulta)), '{}');
  -- Minimum matching terms: 1 if <= 2 terms, 2 if 3-4, 40% if 5+
  min_en := case when cardinality(lex_en) <= 2 then 1 when cardinality(lex_en) <= 4 then 2
                 else ceil(cardinality(lex_en) * 0.4)::int end;
  min_pt := case when cardinality(lex_pt) <= 2 then 1 when cardinality(lex_pt) <= 4 then 2
                 else ceil(cardinality(lex_pt) * 0.4)::int end;

  return query
  with sem as (                       -- semantic branch (skipped when v is NULL)
    select t.id, row_number() over (order by t.embedding <=> v) as rk
    from kb.trechos t
    where v is not null
      and (p_topicos is null or t.topicos && p_topicos)
      and (t.embedding <=> v) <= p_dist_max
    order by t.embedding <=> v
    limit 20
  ), cand as (                        -- lexical candidates: count query terms present in each excerpt
    select t.id, t.tsv, t.idioma,
           (select count(*) from unnest(case when t.idioma = 'pt' then lex_pt else lex_en end) l
             where l = any (tsvector_to_array(t.tsv)))::int as termos
    from kb.trechos t
    where (p_topicos is null or t.topicos && p_topicos)
      and cardinality(case when t.idioma = 'pt' then lex_pt else lex_en end) > 0
  ), fts as (                         -- lexical branch: OR query, ranked by matched terms then ts_rank_cd
    select c.id, row_number() over (order by c.termos desc,
             ts_rank_cd(c.tsv, to_tsquery('simple', array_to_string(array(select quote_literal(l)
                 from unnest(case when c.idioma = 'pt' then lex_pt else lex_en end) l), ' | ')), 32) desc) as rk
    from cand c
    where c.termos >= case when c.idioma = 'pt' then min_pt else min_en end
    order by rk
    limit 20
  ), rrf as (                         -- Reciprocal Rank Fusion (k = 60)
    select id, sum(1.0 / (60 + rk))::real as sc
    from (select id, rk from sem union all select id, rk from fts) u
    group by id
  ), one_per_doc as (                 -- diversity: best excerpt per document
    select r.id, r.sc, row_number() over (partition by t.documento_id order by r.sc desc) as n
    from rrf r join kb.trechos t on t.id = r.id
  )
  select t.id, d.autor, d.ano, t.secao, d.licenca, d.tipo, d.url, left(t.texto, 900), o.sc
  from one_per_doc o
  join kb.trechos t   on t.id = o.id
  join kb.documentos d on d.id = t.documento_id
  where o.n = 1
  order by o.sc desc
  limit p_k;
end $$;

reset role;

-- Least privilege: new functions are EXECUTE-able by PUBLIC by default. Revoke first, then grant.
revoke all on all tables    in schema kb from public;
revoke all on all functions in schema kb from public;
-- On Supabase also: revoke ... from anon, authenticated;
grant usage on schema kb to kb_reader, kb_ingest;
grant execute on function kb.buscar(text, text, text[], int, real) to kb_reader;
grant execute on function kb.register_document(jsonb), kb.insert_excerpts(bigint, jsonb) to kb_ingest;

-- Verification: expect security definer = true, fixed search_path, reader can execute, public cannot
select p.proname, p.prosecdef, p.proconfig,
       has_function_privilege('kb_reader', p.oid, 'EXECUTE') as kb_reader,
       has_function_privilege('public',    p.oid, 'EXECUTE') as public
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'kb' order by 1;

commit;

-- Example call (lexical only, no embedding):
--   select * from kb.buscar('false breakout with weak volume', null, array['price-action'], 3);
