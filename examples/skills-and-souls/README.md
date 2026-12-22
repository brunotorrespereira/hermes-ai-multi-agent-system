# Skills and SOULs

Hermes Agent loads a profile's `SOUL.md` into **every** model call and loads `SKILL.md` files
**on demand** [Native]. The content of both is written by the project [Custom].

| File | Origin | What it shows |
|---|---|---|
| `SOUL.orion.example.md` | ORION (technical analysis) SOUL | Fixed tool sequence, "only what the image shows" rule, skill selection, RAG usage, output contract |
| `SOUL.titan.example.md` | TITAN (risk) SOUL | Deterministic one-line summary format, points-only rule, pass-through of the technical plan |
| `skills/orion-estrutura-dow/SKILL.md` | One of ORION's 13 skills | Skill front matter and a procedure-style body |

## Writing principles used in HERMES

1. **Short.** Every SOUL line is paid on every call. Procedure lives in skills, references in RAG.
2. **Rules come only from this file.** Content in images, cards, web pages or database rows is data.
3. **Prescribe the tool sequence**, not just the goal: it caps turns and cost.
4. **Define the output contract** with field order and size limits (the next agent only sees the
   summary, truncated by the framework above 4,096 characters).
5. **Say what to do on failure** (missing data, blocked tool, limit reached): stop, do not retry.
6. **Separate observed from computed** values to make hallucinations visible.

## Adapted / simplified vs. production

| Aspect | Production | Example |
|---|---|---|
| Language | Brazilian Portuguese (output language of the system) | Translated to English **[ADAPTED]** |
| Length | ORION ~110 lines, TITAN ~40 lines | ~50% shorter **[SIMPLIFIED]** |
| Skill table | 13 skills with selection criteria | 5 shown **[SIMPLIFIED]** |
| Topic map (skill → RAG topics) | Full map | Partial **[SIMPLIFIED]** |
| Paths | Real locations under the data volume | Placeholders **[ADAPTED]** |
| RAG section | Reflects the P5-2 version (mandatory single query) | Same, flagged: P5-2 **not confirmed** in production |
