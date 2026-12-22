# 03 — Skills

## Mechanism [Native]

A Hermes Agent skill is a Markdown file (`SKILL.md`) with YAML front matter (`name`,
`description`, `version`, `metadata.tags`) followed by instructions. Skills let an agent load
specialised knowledge **on demand** instead of carrying it in the SOUL on every call.

## Implementation [Custom]

ORION has **13 skills** written for this project. Design choices:

- **Read-only, on demand.** The generic `skills` toolset is disabled; ORION reads skill files with a
  file tool restricted to the skills directory. Files are owned by root and read-only to the agent.
- **At most 3 per analysis,** chosen after reading the images, according to what is actually
  visible, and read in **one parallel round** (no extra model turn).
- **Skills never override the golden rule:** only visible data is used. Confluence weights are
  heuristics, not probabilities of success.
- **Short:** each file has roughly 25–35 lines.

## Catalogue

| Skill | Topic | Selected when |
|---|---|---|
| `orion-estrutura-dow` | Dow theory, market structure (highs/lows, BOS, CHoCH), trend vs. range | Highs and lows are legible |
| `orion-suportes-resistencias` | Identifying and ranking supports, resistances and session reference levels | Levels and zones |
| `orion-rompimentos-pullbacks` | Breakouts, pullbacks, false breakouts, stop hunts; confirmation and failure criteria | Price near a broken or breaking level |
| `orion-price-action` | Candles in context: rejection, absorption, momentum, exhaustion | Relevant candles at a level |
| `orion-padroes-candles` | Engulfing, hammer, shooting star, doji, harami, morning/evening star, tweezers | Candle patterns at a level |
| `orion-elliott` | Elliott waves **as a hypothesis**: impulsive/corrective counts, inviolable rules, invalidation | Wide impulse with clear pivots |
| `orion-fibonacci` | Retracements and projections on visible impulses; entries and targets | Wide impulse with clear pivots |
| `orion-medias-moveis` | Slope, order, distance and crossovers of visible moving averages | Moving averages visible |
| `orion-vwap-volume-profile` | VWAP and bands; volume profile (POC, VAH, VAL, HVN, LVN) | VWAP or profile visible |
| `orion-volume-fluxo-book` | Volume, time & sales, order book, and the limits of reading them from screenshots | Volume, tape or book visible |
| `orion-multitimeframe-confluencia` | Multi-timeframe reading and confluence scoring for bias and confidence | 2–3 screenshots, or to score confidence |
| `orion-plano-operacional` | Building the plan: entry region, trigger, stop, targets, invalidation, tick rounding | Doubt on stop, targets or rounding |
| `orion-win-wdo` | Contract specifics: tick size, expiries, gaps, events, session behaviour | Doubt on contract particularities |

## Relationship with the RAG library

Skills hold **procedure** ("how to read and apply"); the RAG library holds **references** ("what
the literature says", with citations). Each skill maps to one or more library topics so ORION's
single library query is filtered consistently with the skills it chose (see [06-rag](06-rag.md)).

## Measured usage

Before the RAG changes, ORION read exactly three skills in every real analysis; 8 of the 13 skills
had been used across real analyses, the most frequent being structure/Dow, supports/resistances
and the operational plan. Skills are therefore an **active** component.
