---
type: topic
id: instructions
summary: What belongs in AGENTS.md or CLAUDE.md, which rules to enforce in code instead, and which lines to delete as models improve.
last_reviewed: 2026-11-05
---

# Instructions

**Bottom line:** An instruction file holds only what the agent can't find out on its own. A rule that must always hold goes into a hook, CI check or permission, because rewording or moving the line doesn't change compliance. Delete nudges written for older models, and keep one shared AGENTS.md for every agent you run.

```mermaid
flowchart TD
  A["Candidate line for the instruction file"] --> B{"Must it always hold?"}
  B -- yes --> C["Hook, CI check or permission · INS-02"]
  B -- no --> D{"Can the agent find it in the code or docs?"}
  D -- yes --> E["Cut it · INS-01"]
  D -- no --> F{"Written to push an older model?"}
  F -- yes --> G["Delete or soften it · INS-03"]
  F -- no --> H["Keep it in the shared AGENTS.md · INS-04"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| INS-01 | **Write only what the agent can't discover**: non-standard commands, traps, conventions, definition of done. Cut repo overviews and unedited /init output. | current | strong | general | [arXiv 2602.11988](https://arxiv.org/abs/2602.11988) · [arXiv 2601.20404](https://arxiv.org/abs/2601.20404) |
| INS-02 | **Move every must-hold rule out of prose** into a hook, linter, CI check or permission. Rewording, shortening or moving the line doesn't raise compliance. | current | strong | general | [arXiv 2605.10039](https://arxiv.org/abs/2605.10039) · [Cramer](https://cra.mr/a-little-determinism) |
| INS-03 | **Delete nudges written for older models**, such as CRITICAL/MUST, 'run the tests' or 'read X before every edit'; current models over-apply them. | current | strong | general | [Anthropic guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) · [OpenAI](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) · [Katz 05:00](https://youtu.be/7Y4sbZgBdnc?t=300) |
| INS-04 | **Keep one shared AGENTS.md for every agent**, free of agent-specific syntax; Claude-only lines go in a CLAUDE.md under `@AGENTS.md`. | current | single | general | [Claude Code docs](https://code.claude.com/docs/en/memory#share-one-file-with-other-coding-tools) · [Codex docs](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |

## Notes

- **INS-01:** Measured: context files didn't raise task success and added over 20% inference cost; repo overviews didn't help, non-standard practices did (2602.11988). An AGENTS.md cut median runtime 29% and output tokens 17% at similar completion on 124 PRs (2601.20404). Both studies predate Claude 5 and GPT-6; recheck.
- **INS-02:** Measured: in 1,650 Claude Code sessions (mostly Sonnet 4.6), file size, rule position, file structure and conflicts had no detectable effect, while the odds of compliance fell about 5.6% with each function the agent wrote. Cramer (Sentry) got predictable behavior from an egress proxy, not from AGENTS.md (AUT-05).
- **INS-03:** True for Claude Opus 4.5 and later and for GPT-6 Astra. Anthropic: aggressive wording now over-triggers tools and subagents. OpenAI: test reminders cause needless testing; use contextual pointers (database.md for schema changes). Katz re-tests each guardrail as models improve, logs every shim, and has a bot open a PR deleting any shim that stops firing ([16:12](https://youtu.be/7Y4sbZgBdnc?t=972)).
- **INS-04:** Claude Code reads AGENTS.md itself only when no CLAUDE.md exists, unless Project instructions is claude-md-and-agents-md; the import works either way, and Edit and Write refuse to write through a symlinked CLAUDE.md. Codex joins files up to 32 KiB (`project_doc_max_bytes`), then cuts the rest with only a log warning ([OpenAI Codex source](https://github.com/openai/codex/blob/rust-v0.155.0-alpha.16.3/codex-rs/core/src/agents_md.rs#L142-L178)).

## Replaced and rejected

- None yet; first version (2026-11-05).
