# Agentic coding playbook

How top practitioners work with coding agents, kept short and current. Agents:
read [INDEX.md](INDEX.md), then open only the topic page you need. People:
start with [OVERVIEW.md](OVERVIEW.md), a one-page map in diagrams.

**Focus: agentic coding only.** Harnesses (instruction files, skills, hooks,
subagents, MCP), ways of working with coding agents, and the software
lifecycle with AI (plan, build, review, test, ship, operate). General AI news,
business advice and anything without a coding agent stay out.

Every practice credits where it comes from: the Evidence column links to the
exact moment in a talk, or to the article, docs or paper. The full list is in
[SOURCES.md](SOURCES.md). Pages are reviewed every week, and newer evidence
replaces older advice.

## Where to look

| Question | Open |
| --- | --- |
| What should I do about X? | [INDEX.md](INDEX.md) → `topics/<topic>.md` |
| Who said it? | the Evidence column, and [SOURCES.md](SOURCES.md) |
| What changed recently? | [CHANGELOG.md](../CHANGELOG.md) |
| What does a term mean? | [GLOSSARY.md](GLOSSARY.md) |

## Topic page format

The template is [_templates/topic.md](_templates/topic.md).

1. **Frontmatter:** `type: topic`, `id`, `summary` (under 140 characters),
   `last_reviewed`.
2. **Bottom line:** 2–4 sentences an agent can act on as they stand.
3. **Diagram:** one small Mermaid diagram of the practice, at most 12 nodes.
4. **Practices:** one table, at most 12 rows:
   `ID | Do this | Status | Strength | Scope | Evidence`.
5. **Notes:** one line per practice that needs a why or a caveat, keyed by ID.
6. **Replaced and rejected:** one line each, with what replaced it and why.

Each page has at most 80 lines. `scripts/kb_check.py` enforces this, and CI
runs it on every push to main and every pull request.

### Columns

- **ID:** a topic prefix and number, such as `INS-03`. IDs are never reused.
- **Do this:** an imperative of at most 25 words. Bold the action.
- **Status:**
  - `current`: the practice to follow now;
  - `contested`: strong sources disagree.
- **Strength:**
  - `strong`: two or more independent sources, or one measured result;
  - `single`: one source;
  - `opinion`: argued, not shown.
- **Scope:** `general`, or the one agent it applies to (`claude-code`,
  `codex`, `cursor`, …). A model-dependent practice names the model in its
  note, for example "true for Opus 5.x".
- **Evidence:** links to the exact moment: `[Katz 06:12](https://youtu.be/7Y4sbZgBdnc?t=372)`.
  Only public primary sources: a video, an article, docs or a repo.

## Rules

1. **Practice first.** No narrative, no "in this talk he says". Quote only
   when the exact words are the evidence, and never more than 15 words.
2. **Earn the row.** Keep a practice only if a skilled agentic coder would
   do something differently tomorrow after reading it. Platitudes ("review AI
   output carefully") are dropped.
3. **Budget.** At most 12 practices a topic. A new one must beat the weakest
   to get in.
4. **One home per fact.** A practice lives on one page; others link to its ID.
5. **Independence.** Two talks from the same company, or a creator and their
   own product, count as one source.
6. **Overwrite, don't pile up:**
   - same advice: add the evidence;
   - sharper advice: rewrite the row;
   - contradicting advice: replace the row only with evidence at least as
     strong; otherwise mark both `contested`;
   - a new model: re-check every practice whose note names an older model.
7. **Pages show the current picture.** Git holds the history. A replaced
   practice leaves one line under "Replaced and rejected".
8. **Credit, don't copy.** Every row is written in our own words and links to
   its source; no source text is copied beyond a short quote.

## License

The text in this folder is CC BY 4.0 ([LICENSE.md](LICENSE.md)). The ideas
belong to the people credited in each row.
