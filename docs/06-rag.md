# 06 — RAG Knowledge Library

> **Status: Implemented and tested.** The library, schema, search function and MCP tool are
> installed, and retrieval was validated in the real flow. The **P5-2** change (mandatory single
> query per analysis, per-card quota, direct tool exposure) has **not been confirmed as applied**.

The entire RAG pipeline is **[Custom]**; Hermes Agent has no built-in retrieval layer. It reuses the
existing Supabase project and adds no new service.

## Goal

Give ORION short, relevant and **citable** excerpts of trustworthy technical material, with minimal
extra cost and without changing its method. Retrieved text supports or challenges a criterion; it
never replaces what the chart shows.

## Pipeline

```
Curation (local workstation)      Ingestion (manual, outside the agents)     Supabase · PostgreSQL
 sources catalogue + licenses ──>  validate, embed (bge-m3), insert  ──────>  schema conhecimento
 download, clean, split, dedupe     one transaction per document                documentos / trechos
                                                                                 buscar()  (hybrid)
ORION ──MCP stdio──> conhecimento_db ──1 query embedding──> buscar() ──> ≤ 3 cited excerpts
```

The agents **never write** to the library.

## Curation

- Every document carries a **license** and type before ingestion: public domain, CC BY-SA 4.0,
  CC BY 4.0, official document, or own summary.
- **Copyrighted books are never ingested as full text**; they appear only as metadata and
  self-written summaries based on sources actually consulted.
- Wikipedia articles are pinned to a fixed revision.
- Excerpts of 500–900 characters; duplicates removed by normalised hash.
- Two batches were curated and ingested:

| Batch | Documents | Excerpts | Main content |
|---|---|---|---|
| 1 | 26 | 370 | Wikipedia (technical analysis concepts) and Hamilton, *The Stock Market Barometer* (1922) |
| 2 | 26 | 287 | Wyckoff (1922), an open-access Brazilian day-trading study, Wikipedia (risk, behavioural finance, order flow), own summaries of B3 contract specs and of academic studies on technical-trading rules |
| **Total** | **52** | **657** | ~5.5 MB including vectors |

Measured embedding cost for both batches: **under US$ 0.001**.

## Data model

| Table | Key columns |
|---|---|
| `conhecimento.documentos` | title, author, year, work/edition, URL, license (required, with justification), type, language, collection date, content hash |
| `conhecimento.trechos` | document, section/page, text, controlled `topicos[]`, generated `tsvector` (Portuguese/English), `embedding vector(1024)` |

Both tables have RLS and no direct grants; access is only through functions. No HNSW index yet:
with a few thousand excerpts exact search is fast and saves database memory (index planned only
beyond ~20k excerpts; pgvector HNSW supports up to 2,000 dimensions).

## Retrieval

1. ORION issues **one** query per analysis, in the same parallel round as the skill reads (no extra
   model turn), with 1–3 topics consistent with the chosen skills.
2. The MCP server computes one **bge-m3** embedding (~30 tokens).
3. `conhecimento.buscar()` runs a **hybrid search**:
   - cosine similarity with **pgvector** (minimum similarity 0.60);
   - PostgreSQL **full-text** with language-aware normalisation and an OR-with-minimum-terms rule
     (the first version required all terms and returned nothing for long queries; fixed and
     re-validated);
   - topic filter;
   - fusion by **reciprocal rank fusion (RRF)**.
4. Cut: k ≤ 3, one excerpt per document, ≤ 900 characters per excerpt, ≤ 2,400 in total.
5. Degradation: embedding failure → full-text only (zero cost); database failure → empty result,
   analysis continues with SOUL and skills.

### Why bge-m3

Multilingual (Portuguese queries over English classics land in the same vector space), 1024 dense
dimensions, no instruction prefix, and roughly US$ 0.01 per million tokens. Query and documents
must use the same model; changing models requires re-embedding the library.

## Validation history

| Date | Evidence |
|---|---|
| 2026-12-01 | Integrated test: 1 hybrid query, 3 excerpts returned, a retrieved author cited by ORION in its references |
| 2026-12-01 → 12-15 | Real analyses: **no** library queries — the tool was hidden behind tool search and the SOUL said "only if skills are not enough" |
| 2026-12-18 | Read-only diagnosis confirmed the cumulative-quota defect and the hidden-tool cause |
| 2026-12-21 | Real analysis: ORION cited a library document; read-only check of that call confirmed `ok=true`, mode `hybrid`, 3 excerpts returned |

The execution-trace line reported "no excerpt retrieved" for the 2026-12-21 analysis although
excerpts were returned. Cause: MCP results are stored inside the framework's untrusted-result
envelope, which the trace parser did not unwrap. A corrected parser (42 tests) is prepared and not
yet applied. This is a **reporting** defect; retrieval itself worked.

## P5-2 — not confirmed

P5-2 groups three changes for ORION: tool search off (direct tool), one mandatory query per analysis
in the skills round, and a per-card query quota. Two documented installation attempts stopped
**before changing anything** (each due to a defect in the installer's verification step, both
corrected). Retrieval did occur on 2026-12-21, but the project documentation does not record a
successful P5-2 installation or the planned post-installation audit. It is therefore classified as
**not confirmed** until the audit is run.

## Cost per analysis

≈ 1,500 extra input tokens (excerpts plus the tool schema) and a negligible embedding charge:
**under 1% of the cost of an analysis**.
