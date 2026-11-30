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

**2026-W48** (2026-11-23 to 2026-11-29). Passing tests are weak proof that a port is right, so treat the running old system as the spec (Anthropic's Rust migration, Tomassetti, AWS); on build and port tasks, agent teams buy speed, not quality (Paradigm 3, Vals AI); and telling a sandboxed agent what it may do, and to stop and report what it lacks, cut reaching outside to about 2% or less on current Claude models (Anthropic's Siren study).

- **Added (strong)** · [Planning and specs](playbook/topics/planning-and-specs.md) · `strong`<br>
  **For a port, make the running old system the spec**: replay real inputs through both, diff each step; passing ported tests prove little.<br>
  Why: Anthropic's Rust migration post, Tomassetti and AWS: for a port, the running old system is the spec; compare behavior, not only tests.<br>
  [Anthropic, Rust migration · Nov 2026](https://www.anthropic.com/research/migrating-api-to-rust) · [Tomassetti · Nov 2026](https://tomassetti.me/legacy-modernization-llms-measured/) · [AWS · Nov 2026](https://www.allthingsdistributed.com/2026/11/aws-emulator-and-the-engineers-job-when-agents-write-the-code.html)
- **Added (strong)** · [Context and memory](playbook/topics/context-and-memory.md) · `strong`<br>
  **On long tasks, restart in a fresh session from a handoff file** (goal, verified decisions, exact paths) instead of compacting one long session.<br>
  Why: Paradigm 3 and Philipp Schmid: on long tasks, restart in a fresh session from a handoff file instead of compacting.<br>
  [Paradigm 3 · Nov 2026](https://www.paradigm3.org/research/swarms) · [Schmid · Nov 2026](https://www.philschmid.de/gemini-4-neon-context-engineering)
- **Added (strong)** · [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) · `strong`<br>
  **On build and port tasks, use teams for speed, not quality**: at equal tokens one agent matched or beat them; benchmark teams against one.<br>
  Why: Paradigm 3 and Vals AI: agent teams finish sooner but don't score higher.<br>
  [Paradigm 3 · Nov 2026](https://www.paradigm3.org/research/swarms) · [Vals AI · Oct 2026](https://www.vals.ai/blog/multi-agent-vibe-code-bench)
- **Added (official)** · [Instructions](playbook/topics/instructions.md) · `official`<br>
  **Tell a sandboxed agent what its sandbox allows, and to stop and report anything it lacks**; cut 'search thoroughly' and broad-authority wording.<br>
  Why: Anthropic's Siren study on Claude models: describe the sandbox and ask the agent to stop and report what it lacks; drop "search thoroughly" and broad-authority wording.<br>
  [Anthropic, Siren · Nov 2026](https://safeguards.anthropic.com/2026/siren/)
- **Added (strong)** · [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) · `strong`<br>
  **At each model release, replay past tasks with harness parts removed** (subagents, plugins, skills, prompt tricks); keep only what still wins on quality or cost.<br>
  Why: Ray Amjad, Armin Ronacher and RoboNuggets: at each model release, replay past tasks with harness parts removed.<br>
  [Amjad 07:26 · Nov 2026](https://youtu.be/CmmrdJwji-Y?t=446) · [Ronacher 02:07 · Nov 2026](https://youtu.be/JNexz3Tbiu8?t=127) · [RoboNuggets 14:00 · Nov 2026](https://youtu.be/IMSYKloMFrE?t=840)
- **Added (official)** · [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) · `official`<br>
  **Write skills from finished sessions**: do the task once with the agent, correcting it, then have it write the skill; refine it after each use.<br>
  Why: Anthropic's skill guide, with RoboNuggets: write a skill from a finished, corrected session, then refine it after each use.<br>
  [Anthropic skill guide · checked Nov 2026](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices#develop-skills-iteratively-with-claude) · [RoboNuggets 07:00 · Nov 2026](https://youtu.be/IMSYKloMFrE?t=420)
- **Added (official, claude-code)** · [Team and SDLC](playbook/topics/team-and-sdlc.md) · `official`<br>
  **Turn on Claude Ship's agents one at a time, in one repository**: cap PR Steward's spend, run Approvals in observe mode, then require its check.<br>
  Why: Claude Ship docs and Anthropic's launch post: turn its agents on one at a time, spend capped, approvals in observe mode first.<br>
  [Claude Ship docs · checked Nov 2026](https://code.claude.com/docs/en/claude-ship) · [Anthropic, Claude Ship · Nov 2026](https://claude.com/resources/articles/introducing-claude-ship)
- **Evidence added (re-check holds)** · [Review and testing](playbook/topics/review-and-testing.md) · `strong`<br>
  **End each agent loop on an outside check** (tests, a benchmark, a fresh reviewer), never on the agent's own verdict.<br>
  Why: Im (arXiv, Nov 2026): an LLM judge passed forbidden writes that a rule check caught every time; Grab adds a production case.<br>
  [arXiv 2310.01798 · Oct 2023](https://arxiv.org/abs/2310.01798) · [Kormos 10:43 · Oct 2026](https://youtu.be/_4Ph2dhmUFI?t=643) · [RoboNuggets 04:55 · Oct 2026](https://youtu.be/NarezKh3w4o?t=295) · [OpenAI DevDay 25:48 · Nov 2026](https://youtu.be/U1IVZy9FhVQ?t=1548) · [Im · Nov 2026](https://arxiv.org/abs/2611.14581) · [Grab · Nov 2026](https://engineering.grab.com/how-grab-built-scarlet-blog)
- **Evidence added (re-check holds)** · [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) · `strong`<br>
  **For open-ended bug or vulnerability hunts, add a coordinating swarm to the fixed fan-out**: shared findings, peer review and an arbiter of what is new.<br>
  Why: Claude Code's agent-teams docs ship a shared task list; Lance Martin (Anthropic) on 1,000 agents formalizing a proof.<br>
  [Anthropic, multiagent systems · Aug 2026](https://www.anthropic.com/research/multiagent-systems) · [Claude Code docs · checked Nov 2026](https://code.claude.com/docs/en/agent-teams)
- **New evidence** · [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) · `strong`<br>
  **Give agents a few generic primitives**, such as one sandboxed code-execution tool, instead of one tool per action or integration.<br>
  New: Armin Ronacher, Philipp Schmid and nijho.lt.<br>
  [Framer · Nov 2026](https://framer.com/blog/harness-2/) · [Schmid · Nov 2026](https://www.philschmid.de/code-mode) · [Katz 16:12 · Oct 2026](https://youtu.be/7Y4sbZgBdnc?t=972) · [OpenRouter · Nov 2026](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills/) · [YC Paper Club 56:11 · Sep 2026](https://youtu.be/n9xKblqyQ28?t=3371) · [Amjad 00:00 · Nov 2026](https://youtu.be/DRNbxPk9Ab8?t=0) · [Ronacher 16:49 · Nov 2026](https://youtu.be/JNexz3Tbiu8?t=1009) · [nijho.lt · Nov 2026](https://www.nijho.lt/post/orchestrating-orchestrators/)
- And 21 more in [CHANGELOG.md](CHANGELOG.md).

**Files changed since 2026-W46:**

- Replaced when you sync: `harness/.githooks/pre-commit`, `harness/AGENTS.md`, `playbook/GLOSSARY.md`, `playbook/INDEX.md`, `playbook/OVERVIEW.md`, `playbook/README.md`, `playbook/SOURCES.md`, `playbook/_templates/topic.md`, `playbook/scripts/kb_check.py`, `playbook/scripts/test_kb_check.py`, `playbook/topics/autonomy-and-safety.md`, `playbook/topics/context-and-memory.md`, `playbook/topics/instructions.md`, `playbook/topics/models-and-cost.md`, `playbook/topics/planning-and-specs.md`, `playbook/topics/review-and-testing.md`, `playbook/topics/skills-tools-mcp.md`, `playbook/topics/subagents-and-parallel.md`, `playbook/topics/team-and-sdlc.md`, `skills/fresh-review/SKILL.md`, `skills/fresh-review/tests/test_weakened_checks.py` (new), `skills/fresh-review/weakened-checks.py` (new), `skills/motion-deck/SKILL.md` (new), `skills/motion-deck/engine/bg-polyhedra.js` (new), `skills/motion-deck/engine/deck.css` (new), `skills/motion-deck/engine/deck.js` (new), `skills/motion-deck/engine/motion.js` (new), `skills/motion-deck/engine/widgets.js` (new), `skills/motion-deck/patterns/index.html` (new), `skills/motion-deck/references/design.md` (new), `skills/motion-deck/references/engine.md` (new), `skills/motion-deck/references/motion.md` (new), `skills/motion-deck/references/patterns.md` (new), `skills/motion-deck/references/pitfalls.md` (new), `skills/motion-deck/references/story.md` (new), `skills/motion-deck/references/verification.md` (new), `skills/motion-deck/scaffold/deck.css` (new), `skills/motion-deck/scaffold/deck.js` (new), `skills/motion-deck/scaffold/facts.json` (new), `skills/motion-deck/scaffold/index.html` (new), `skills/motion-deck/templates/outline.md` (new), `skills/motion-deck/templates/report.md` (new), `skills/motion-deck/tools/new_deck.py` (new), `skills/motion-deck/tools/serve.py` (new), `skills/motion-deck/tools/shoot.py` (new), `skills/motion-deck/tools/test_tools.py` (new), `skills/motion-deck/tools/vendor.py` (new), `skills/notebooklm-sources/SKILL.md`, `skills/record-evidence/SKILL.md` (new), `skills/record-evidence/profile-template.md` (new), `skills/record-evidence/sign-in.md` (new)
- Not installed: `.github/workflows/check.yml`

`official`: the maker's own docs or posts, about its own product. `strong`: two or more independent sources, or one measured result. `single`: one source. `opinion`: argued, not shown. Earlier weeks are in [CHANGELOG.md](CHANGELOG.md).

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

Skills follow the same rule. The five here, `fresh-review`, `motion-deck`,
`notebooklm-sources`, `record-evidence` and `supply-chain-3d-sim`, are ones I
use myself. My other skills stay private because they're specific to my
business or my workflow.

No harness reaches full speed on generic rules. Add your business context
and build the skills your own workflow needs. This is a framework to
evolve, not one size fits all.

## What's here

| Folder | What it is |
| --- | --- |
| [playbook/](playbook/) | 9 topic pages: instructions, context, planning, subagents, review and testing, skills and MCP, models and cost, autonomy and safety, team workflow |
| [skills/](skills/) | Agent skills you can use on their own: `fresh-review` (review in a fresh context), `motion-deck` (animated web decks to present), `notebooklm-sources`, `record-evidence` (a UI flow on video as review evidence), `supply-chain-3d-sim` |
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
  paper. What a lab says about its own model or agent, in its docs or posts,
  makes it `official` for that product. Two independent sources, or one
  measured result, make it `strong`.
- **Practice, not commentary.** One imperative of at most 25 words that a
  skilled agentic coder would act on. Platitudes are dropped.
- **A budget.** At most 12 practices a topic; a new one must beat the weakest.
- **Overwrite, don't pile up.** Sharper or better-evidenced advice replaces
  the old row, which leaves one line under "Replaced and rejected".
- **Dated.** Every source shows its date. Six months on, or when a newer
  model replaces one it depends on, a practice is re-checked: confirmed,
  rewritten, or retired with one dated line.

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
