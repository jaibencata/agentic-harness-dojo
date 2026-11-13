# Agentic Harness Dojo

[![check](https://github.com/jaibencata/agentic-harness-dojo/actions/workflows/check.yml/badge.svg)](https://github.com/jaibencata/agentic-harness-dojo/actions/workflows/check.yml)
[![updated](https://img.shields.io/github/last-commit/jaibencata/agentic-harness-dojo?label=updated)](CHANGELOG.md)
[![code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![text: CC BY 4.0](https://img.shields.io/badge/text-CC%20BY%204.0-lightgrey)](playbook/LICENSE.md)

**Stay ahead in agentic coding without chasing. Spend your time shipping.**

Agentic coding changes every month. The engineers getting 10x out of their
agents keep adapting, and a month without updates leaves your harness behind.
Keeping up means watching every talk, reading every release note, retuning
your harness for each new model and trying every new way of working your
favorite experts share.

This repo does that for you. It follows how top engineers work with agents
and what frontier labs like Anthropic and OpenAI ship, keeps what holds up,
and hands you more than notes:

- **a harness to install**: the practices built into instructions,
  permissions and subagents;
- **a playbook**: short practices, each rated by its evidence and linked to
  its source;
- **skills** you can use on their own.

Reviewed weekly. Works with Claude Code, Codex and any agent that reads
`AGENTS.md`.

**[Read the playbook](playbook/OVERVIEW.md)** · **[Install the harness](harness/README.md#install)** · **[Browse the skills](skills/)** · **[What changed this week](#this-week)**

```mermaid
flowchart TB
  subgraph workloop["The working loop"]
    direction LR
    INS["Instructions:<br/>short, enforced in code"] --> PLN["Plan:<br/>a spec per change"]
    PLN --> SUB["Build: parallel agents,<br/>one task each"]
    SUB --> REV["Review and test:<br/>outside checks decide"]
    REV --> TEAM["Ship within<br/>review capacity"]
    TEAM -->|what broke becomes<br/>a rule or a check| INS
  end
  subgraph across["Across every step"]
    direction LR
    CTX["Context and memory"] ~~~ SKL["Skills, tools, MCP"] ~~~ MOD["Models and cost"] ~~~ AUT["Autonomy and safety"]
  end
  across -.-> workloop
```

> [!TIP]
> Using an agent? One line in your `CLAUDE.md` or `AGENTS.md` points it at the playbook. See [Start here](#whats-here).

## This week

**2026-W46** (2026-11-09 to 2026-11-15). Running many builders: talk to one manager session that writes no code, poll builders on a schedule, and let one merge-queue agent own shared numbers such as migration IDs (Carson, single source).

- **Added** · [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) · `single`<br>
  **Run builders through one manager session that never writes code**: you talk only to it, and cap its builders at what you can follow.<br>
  [Carson 01:56](https://youtu.be/BTtyguoPvBU?t=116) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208)
- **Added** · [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) · `single`<br>
  **Give one merge-queue agent the shared sequences of parallel PRs**, such as database migration numbers, and let it order the merges.<br>
  [Carson 08:43](https://youtu.be/BTtyguoPvBU?t=523)
- **Added** · [Review and testing](playbook/topics/review-and-testing.md) · `single`<br>
  **Make each builder attach a recording of the feature in use with its test results**, and watch it yourself, full screen, before approving.<br>
  [Carson 05:38](https://youtu.be/BTtyguoPvBU?t=338)
- **New evidence** · [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) · `strong`<br>
  **Put the workflow in code**: a script or state machine owns order, gates, retries and done-criteria; agents adapt only inside each step.<br>
  New: Carson polls builders with a 15-minute scheduled job because the manager is not deterministic.<br>
  [Kormos 03:48](https://youtu.be/_4Ph2dhmUFI?t=228) · [Rosen](https://x.com/JoshARosen/status/2117687393213932003) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208)
- **New evidence** · [Autonomy and safety](playbook/topics/autonomy-and-safety.md) · `strong`<br>
  **Automate a step only if it is checkable, bounded by an attempt cap, traceable, and a human can take over.**<br>
  New: Carson caps review loops at three, then escalates to the manager, then a human.<br>
  [Kormos 12:38](https://youtu.be/_4Ph2dhmUFI?t=758) · [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) · [Martinez 55:57](https://youtu.be/xs-ob87TTzg?t=3357) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208)

**Files changed since the first release:**

- Replaced when you sync: `harness/.githooks/pre-commit`
- Merge by hand: `harness/.gitignore`
- Not installed: `.github/workflows/check.yml`, `harness/README.md`, `sync.sh` (new), `tests/test_sync.py` (new)

`strong`: two or more independent sources, or one measured result. `single`: one source. `opinion`: argued, not shown. Earlier weeks are in [CHANGELOG.md](CHANGELOG.md).

## Why this exists

Over the past year, my harness has had to change with every model:

1. **Staying on task.** Early agents drifted, and so did I. My first harness
   was agents that pulled me back when I wandered.
2. **Code quality.** Models got better at focus but not at restraint, so I
   added rules: don't over-engineer, check your own work.
3. **Unlearning.** The next models did that on their own, and those rules
   became noise. I took them out.
4. **Parallel work.** Faster models made ten PRs at once possible, and keeping
   track of them became the bottleneck. I built tools to see where everything
   stood, until the agent tools caught up.
5. **Now.** Agents write more code than anyone can read. Review moves to
   tests, checks and a fresh reviewer, and people still read what matters.

Each new generation of models retired some rules and created a new
bottleneck. A static harness ages fast, and a stale one can leave today's
models worse off than no harness at all. Keeping it current is ongoing work,
and that's what this repo does.

## Lean, and yours to shape

Some repos ship thousands of skills and agents. This one stays small: a
harness you can't read is hard to maintain and hides what matters, so every
rule earns its place and stale ones come out.

Skills follow the same rule. The three here, `fresh-review`,
`notebooklm-sources` and `supply-chain-3d-sim`, are ones I use myself. My
other skills stay private because they're specific to my business or my
workflow.

No harness reaches full speed on generic rules. Add your business context
and build the skills your own workflow needs. This is a framework to
evolve, not one size fits all.

## What's here

| Folder | What it is |
| --- | --- |
| [playbook/](playbook/) | 9 topic pages: instructions, context, planning, subagents, review and testing, skills and MCP, models and cost, autonomy and safety, team workflow |
| [skills/](skills/) | Agent skills you can use on their own: `fresh-review` (review in a fresh context), `notebooklm-sources`, `supply-chain-3d-sim` |
| [harness/](harness/) | A working agreement to install: `AGENTS.md` for any agent, plus Claude Code extras (rules, subagents by tier, permissions) and a pre-commit guard |
| [sync.sh](sync.sh) | Installs the harness, the playbook and the skills in `~/.claude`, and updates them without touching your own files ([how](harness/README.md#install)) |
| [CHANGELOG.md](CHANGELOG.md) | What changed each week, and which files |

**Start here.** People: [playbook/OVERVIEW.md](playbook/OVERVIEW.md), a one-page
map. Agents: [playbook/INDEX.md](playbook/INDEX.md), then only the page you need.

Point your own agent at it by adding one line to your `CLAUDE.md` or
`AGENTS.md`, with the path to your copy:

```text
Before changing how agents work here (instruction files, skills, subagents, hooks, review loops), read <path>/playbook/INDEX.md, then only the topic page you need.
```

## How a practice earns its row

```mermaid
flowchart LR
  SRC["Sources<br/>talks and posts by top engineers,<br/>lab releases and docs, papers"] --> WK{"Weekly review<br/>does it hold up?"}
  WK -->|kept, rated, credited| PB["Playbook<br/>9 topic pages"]
  WK -.->|weaker or outdated| OUT["Replaced and rejected<br/>one logged line each"]
  PB -->|built into| HAR["Harness<br/>AGENTS.md, settings,<br/>subagents, guard"]
```

- **Evidence first.** Every row links to a public talk, article, doc, repo or
  paper. Two independent sources, or one measured result, make it `strong`.
- **Practice, not commentary.** One imperative of at most 25 words that a
  skilled agentic coder would act on. Platitudes are dropped.
- **A budget.** At most 12 practices a topic; a new one must beat the weakest.
- **Overwrite, don't pile up.** Sharper or better-evidenced advice replaces
  the old row, which leaves one line under "Replaced and rejected".

The full rules are in [playbook/README.md](playbook/README.md).

## Credits

The playbook comes from my own research and daily work with coding agents,
checked against public sources: talks, engineering blogs, product docs and
research papers. Each practice is paraphrased (quotes stay under 15 words)
and links to its source; [playbook/SOURCES.md](playbook/SOURCES.md) lists
them all. The ideas belong to the people who shared them.

See also [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering),
a broad reading list on the same subject.

## License

The skills, the harness and all code: [MIT](LICENSE). The playbook text: [CC BY 4.0](playbook/LICENSE.md).
