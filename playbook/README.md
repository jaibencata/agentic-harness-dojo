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
[SOURCES.md](SOURCES.md). Pages are reviewed every week: newer evidence
replaces older advice, and each practice is re-checked six months after its
newest source.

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
6. **Replaced and rejected:** one line each: what replaced it, or the dated
   source that retired it, and why.

Each page has at most 80 lines. `scripts/kb_check.py` enforces this, and CI
runs it on every push to main and every pull request.

### Columns

- **ID:** a topic prefix and number, such as `INS-03`. IDs are never reused.
- **Do this:** an imperative of at most 25 words. Bold the action.
- **Status:**
  - `current`: the practice to follow now;
  - `contested`: sources of equal weight disagree, or a measured result
    disagrees with the maker.
- **Strength:**
  - `official`: the maker of a model or agent says it about its own product,
    on its own channel (docs, release notes, engineering or launch posts,
    YouTube channel). Trusted on first sight, for that product only. A
    `general` practice is `official` only when every product its note names
    has its maker's word on that product's part of it. The note starts
    "Official: <maker> for <product>" and names any model it depends on;
  - `strong`: two or more independent sources, or one measured result;
  - `single`: one source, waiting for a second;
  - `opinion`: argued, not shown.

  A maker's word on anything else (another company's product, agents in
  general) is one ordinary source, and its forecasts and productivity numbers
  are claims, rated like anyone's. These count as practitioners, not the
  maker: its staff on someone else's stage; guests, customers and partners on
  its own channel; issues, pull requests, comments and anything else users
  made on its sites (shared chats, custom GPTs); and any summary of its pages.
- **Scope:** `general`, or the one agent it applies to (`claude-code`,
  `codex`, `cursor`, …). A model-dependent practice names the model in its
  note, for example "true for Opus 5.x".
- **Evidence:** links to the exact moment, ending with the source's month:
  `[Katz 06:12 · Oct 2026](https://youtu.be/7Y4sbZgBdnc?t=372)`. The month is
  when it was said or written. A living page, such as docs, shows the month it
  was last read and still said it: `[Claude Code docs · checked Nov 2026](https://code.claude.com/docs/en/memory)`.
  A practice is as of its newest source. Only public primary sources: a
  video, an article, docs or a repo.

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
   own product, count as one source. A repost, a summary or a reaction video
   of the same claim is not a second source.
6. **Overwrite, don't pile up:**
   - same advice: add the evidence;
   - sharper advice: rewrite the row;
   - contradicting advice, ranked `official`, `strong`, `single`, `opinion`:
     stronger evidence replaces the row, and weaker evidence leaves the row
     as it is. Equal evidence marks both `contested`, unless the newer source
     names a change released after the older evidence (a model, a feature or
     a default): then the newer replaces the row;
   - except, on a maker's own product:
     - its newest guidance replaces its older guidance;
     - if it contradicts a `general` row, it gets its own row scoped to that
       product, which wins for that product; the general row drops that
       product from its note, and is re-rated if that product made it
       `official`;
     - a measured result against its word marks both `contested`;
   - a source more than six months old, by its own date, can back up a row,
     but can't add, rewrite, replace, contest or retire one on its own;
   - a new model, or six months: rule 9.
7. **Pages show the current picture.** Git holds the history. A replaced or
   retired practice leaves one line under "Replaced and rejected". A practice
   is retired, with no replacement, when it no longer holds or is no longer
   needed (built in, made a default, or done by the model unprompted). Its
   line is dated and links the source that shows the change.
8. **Credit, don't copy.** Every row is written in our own words and links to
   its source; no source text is copied beyond a short quote.
9. **Shelf life.** Six months after a practice's newest source, or after the
   "Re-checked" month in its note, it is re-checked against the makers'
   current docs and recent sources; so is a practice whose note depends on a
   model a newer one has replaced. It is then confirmed with newer dates,
   rewritten, or retired. A practice it keeps ends its note with
   "Re-checked <month>" and what was found, which restarts its six months.
   Finding nothing newer never retires a practice.
   `scripts/kb_check.py --due` lists the practices that are due.
10. **Pitch is not evidence.** When the speaker, the host or a sponsor of a
    talk or post sells or has a stake in a product it discusses, a claim that
    tells you to buy or adopt it or a rival, says it does better, or rests
    only on its seller's numbers about it adds or changes nothing. Advice that
    needs neither that product nor a rival is rated like anyone's. A maker's
    word on its own product, on its own channel, follows `official` instead.

## License

The text in this folder is CC BY 4.0 ([LICENSE.md](LICENSE.md)). The ideas
belong to the people credited in each row.
