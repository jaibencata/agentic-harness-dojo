# NotebookLM sources: templates

## Source header (top of every `NN-topic.md`)

```markdown
# <Title: what this source covers, in plain words>

**Summary:** <one paragraph: what's here and why it matters for the notebook's questions>
**Date:** <YYYY-MM-DD written>; facts checked <YYYY-MM-DD>
**Origin:** <links or file paths this source is built from>
**Key terms:** <5–10 terms, comma-separated>

---
```

## `00-overview.md`

```markdown
# <Notebook name>: overview

**Purpose:** <the questions this notebook answers, and for whom>
**Date:** <YYYY-MM-DD>

## Sources
| # | Source | What it covers |
|---|---|---|
| 02 | <title> | <one line> |

## Not covered
- <what's deliberately out of scope>

## Open questions
- <what the material doesn't settle yet>
```

## `01-glossary.md`

```markdown
# <Notebook name>: glossary

| Term | Meaning |
|---|---|
| <term or acronym> | <one line> |
```

## `sources-to-add.md` (for the user, not a source)

```markdown
# Add these directly in NotebookLM

## Websites (Add source → Website)
- <url>: <why>

## YouTube (Add source → YouTube; public videos with captions only)
- <url>: <why>
```

## `README.md`

```markdown
# <Notebook name>

1. In NotebookLM, create a notebook named "<Notebook name>".
2. Add source → Upload: select every `NN-*.md` file in this folder (not this README, not sources-to-add.md).
3. Add the links in `sources-to-add.md`.
4. Try the prompts below.
```

## Suggested prompts (put the fitting ones in the README)

- **Audio overview focus:** "Focus on <the notebook's main question>. The listener is <audience>. Skip the basics in 01-glossary."
- "Write an FAQ of the 10 questions a newcomer would ask, citing sources."
- "Make a timeline of the decisions and why each was made."
- "What do the sources disagree on, or leave open?"
- "Make a study guide with short-answer questions and an answer key."
