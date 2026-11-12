# Agentic Harness Dojo

[![check](https://github.com/jaibencata/agentic-harness-dojo/actions/workflows/check.yml/badge.svg)](https://github.com/jaibencata/agentic-harness-dojo/actions/workflows/check.yml)
[![updated](https://img.shields.io/github/last-commit/jaibencata/agentic-harness-dojo?label=updated)](CHANGELOG.md)
[![code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![text: CC BY 4.0](https://img.shields.io/badge/text-CC%20BY%204.0-lightgrey)](playbook/LICENSE.md)

Train your agents, train yourself: a playbook, skills and a harness for coding
with agents. Works with Claude Code, Codex and any agent that reads `AGENTS.md`.

How top practitioners work with coding agents, as short practices you can act
on tomorrow. Each one is rated by the strength of its evidence and linked to
its source at the exact moment. Reviewed weekly: newer evidence replaces older
advice, for example when a new model changes how instruction files should be
written.

```mermaid
flowchart TB
  subgraph workloop["The working loop"]
    direction LR
    INS["Instructions: short, enforced in code"] --> PLN["Plan: a spec per change"]
    PLN --> SUB["Build: parallel agents, one task each"]
    SUB --> REV["Review and test: outside checks decide"]
    REV --> TEAM["Ship within review capacity"]
    TEAM -->|what broke becomes a rule or a check| INS
  end
  subgraph across["Across every step"]
    direction LR
    CTX["Context and memory"] ~~~ SKL["Skills, tools, MCP"] ~~~ MOD["Models and cost"] ~~~ AUT["Autonomy and safety"]
  end
  across -.-> workloop
```

## What's here

| Folder | What it is |
| --- | --- |
| [playbook/](playbook/) | 9 topic pages: instructions, context, planning, subagents, review and testing, skills and MCP, models and cost, autonomy and safety, team workflow |
| [skills/](skills/) | Agent skills you can use on their own: `fresh-review` (review in a fresh context), `notebooklm-sources`, `supply-chain-3d-sim` |
| [harness/](harness/) | A working agreement to install: `AGENTS.md` for any agent, plus Claude Code extras (rules, subagents by tier, permissions) and a pre-commit guard |
| [CHANGELOG.md](CHANGELOG.md) | What changed each week |

**Start here.** People: [playbook/OVERVIEW.md](playbook/OVERVIEW.md), a one-page
map. Agents: [playbook/INDEX.md](playbook/INDEX.md), then only the page you need.

Point your own agent at it by adding one line to your `CLAUDE.md` or
`AGENTS.md`, with the path to your copy:

```text
Before changing how agents work here (instruction files, skills, subagents, hooks, review loops), read <path>/playbook/INDEX.md, then only the topic page you need.
```

## How a practice earns its row

- **Evidence first.** Every row links to a public talk, article, doc, repo or
  paper. Two independent sources, or one measured result, make it `strong`.
- **Practice, not commentary.** One imperative of at most 25 words that a
  skilled agentic coder would act on. Platitudes are dropped.
- **A budget.** At most 12 practices a topic; a new one must beat the weakest.
- **Overwrite, don't pile up.** Sharper or better-evidenced advice replaces
  the old row, which leaves one line under "Replaced and rejected".

The full rules are in [playbook/README.md](playbook/README.md).

## Credits

The ideas belong to the people who shared them: conference talks, engineering
blogs from teams shipping with agents, product docs and research papers. Each
row credits its source, and [playbook/SOURCES.md](playbook/SOURCES.md) lists
them all.

See also [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering),
a broad reading list on the same subject.

## License

The skills, the harness and all code: [MIT](LICENSE). The playbook text: [CC BY 4.0](playbook/LICENSE.md).
