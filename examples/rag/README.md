# RAG: hybrid search with pgvector

Example of the HERMES knowledge library: a PostgreSQL schema with **pgvector** and **full-text**
columns, a `SECURITY DEFINER` search function combining both with **reciprocal rank fusion**, and
an MCP server that embeds the query and calls the function.

> Status in production: **implemented and tested**. The per-card quota shown in
> `knowledge_server.py` belongs to **P5-2**, whose application is **not confirmed**.

## Files

| File | Purpose |
|---|---|
| `schema.sql` | Roles, schema, tables (license-aware documents, excerpts with `tsvector` + `vector(1024)`), RLS, grants |
| `hybrid_search.sql` | `kb.buscar()` — the hybrid search function (current corrected full-text version) |
| `knowledge_server.py` | MCP stdio server exposing one tool, `conhecimento_buscar` |

## How the hybrid search works

```
query text ──► bge-m3 embedding (1024-d) ──► semantic branch: cosine distance <= 0.60, top 20
          └──► per-language lexemes ───────► lexical branch: OR with minimum matching terms, top 20
                                                   │
                       RRF: score = Σ 1 / (60 + rank)  across both branches
                                                   │
                one excerpt per document ► top k (≤ 3) ► ≤ 900 chars each
```

- **Why hybrid:** vectors catch paraphrases and cross-language matches (Portuguese query over an
  English classic); full-text catches exact technical terms ("CHoCH", "VWAP") that embeddings blur.
- **Why RRF:** it fuses rankings without calibrating incomparable scores (cosine vs. `ts_rank_cd`).
  60 is the standard RRF constant.
- **Lexical fix (real lesson):** the first version used `websearch_to_tsquery`, which ANDs every
  term; "Dow theory primary trend" returned zero rows. The corrected version normalises lexemes per
  excerpt language and requires a minimum number of matching terms (1 for ≤ 2 terms, 2 for 3–4,
  40% for 5+), ranking by matched terms then `ts_rank_cd`.
- **No vector index yet:** exact scan is fast at a few thousand rows; HNSW only beyond ~20k.
- **Degradation:** if the embedding call fails, the server passes `NULL` and only the lexical branch
  runs; if the database fails, the tool returns `ok=false` and the analysis continues.

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Schema / roles | `conhecimento` schema, project-specific role names | Schema `kb`; roles `kb_owner`, `kb_reader`, `kb_ingest` **[ADAPTED]** |
| Topic vocabulary | 19 controlled topics | 8 topics **[SIMPLIFIED]** |
| Ingestion functions | `registrar_documento`, `inserir_trechos`, `remover_documento`, `estatisticas` | Only `register_document` and `insert_excerpts` **[SIMPLIFIED]** |
| Pre-condition block | Aborts if extension missing or objects already exist | Kept, shortened **[SIMPLIFIED]** |
| Server credentials | Separate root-owned file | Environment variables **[ADAPTED]** |
| Query quota | P5-2 version: per running ORION card read from `kanban.db` | Same idea, simplified **[SIMPLIFIED]**; P5-2 not confirmed in production |
| Curation pipeline | Downloader, cleaner, splitter, dedupe, license catalogue, ingestion with hash checks and token ceiling | **[OMITTED]** (described in `docs/06-rag.md`) |

## Validation

`schema.sql` and `hybrid_search.sql` were executed against a local, disposable PostgreSQL 17 +
pgvector container (not production) with synthetic documents and one-hot test vectors: long
lexical queries return results (the original AND-query defect does not occur), the hybrid branch
fuses both rankings, topic filters apply, one excerpt per document is returned, and `kb_reader`
gets `permission denied` on direct table reads. `knowledge_server.py` was smoke-tested over stdio:
input validation works and, without a database, it degrades to `ok=false` with guidance.
