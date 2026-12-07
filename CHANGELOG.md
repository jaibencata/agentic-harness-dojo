# Changelog

What changed in the playbook each week: practices added, rewritten or replaced,
and new evidence. Each row links to the page it changed in [playbook/](playbook/INDEX.md).
From 2026-W46 on, each week that was published lists the files that changed since
the copy published before it, grouped by what [sync.sh](harness/README.md#install)
does with them. README.md and this file change every week, so they aren't listed.

## 2026-W50 (2026-12-07 to 2026-12-13)

Pick models on your own tasks at your real budget and harness, since leaderboard gaps flip with budget, harness and grader (Fidian, Bhatti and Vaddina on arXiv, BAIR's FrontierCS 2); when you can't yet say what done looks like, iterate in small steps and spec or automate only once you can (Justin McCarthy, MotherDuck, Jason Fried); tell the agent to check the reason you give for a change against the repository before it edits (TPR-Bench on arXiv); vet third-party skills and MCP servers like dependencies (AWS, Ben Chaim); a bare shell harness beat first-party harnesses on frontier models (Freehand on arXiv); Anthropic's honeytoken tripwires caught most sandbox escapes in replay; Claude Code v2.1.336 and v2.1.337 add a subagent wait cap, `background: false` for skills, and auto mode that asks instead of refusing.

| Page | Change | Why |
| --- | --- | --- |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (strong) | Justin McCarthy (Diffusion), Joseph Machado (MotherDuck) and Jason Fried (Every): when done is unclear, iterate in small steps or prototypes; spec it fully, or automate it, only once you can say what done looks like |
| [Models and cost](playbook/topics/models-and-cost.md) | added (strong) | Fidian's benchmark-grader audit, Bhatti and Vaddina (arXiv) and FrontierCS 2 (BAIR): pick models on your own tasks at the budget and harness you'll use |
| [Instructions](playbook/topics/instructions.md) | added (strong) | Sun, TPR-Bench (arXiv): tell the agent to check the reason you give for a change against the repository before it edits |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | rewritten, re-rated single → strong | AWS's MadPot post and Ben Chaim: vet third-party skills and MCP servers like dependencies (trace fetches and installs, pin prompts and tool definitions, sandbox, diff) |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | IBM Technology on vibe and agentic coding |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | IBM Technology on agent sandboxes; the SQLite release post (HackerNoon) |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | IBM Technology on agent sandboxes; Anthropic's honeytokens post, as a note on tripwires |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Tejas Kumar (IBM) on building a harness from an empty loop; Claude Code v2.1.336's subagent wait cap |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Claude Code v2.1.337: auto mode asks instead of refusing, and `claude -p` exits 1 when auto mode can't check an action |
| [Instructions](playbook/topics/instructions.md) | evidence added | Alexander Sklar and Roberth Karman (Microsoft): deny rules in admin-owned config the agent can't edit |
| [Instructions](playbook/topics/instructions.md) | evidence added | Will Larson (lethain.com) on removing bug classes with lints |
| [Planning and specs](playbook/topics/planning-and-specs.md) | note added | Michal Przadka, and dfArena (arXiv): unattended runs log assumptions; vague clarifying answers hurt |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added | Justin McCarthy (Diffusion) |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Tejas Kumar (IBM) on prompt caching; Google's API post on caching |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Freehand (arXiv); Claude Code v2.1.336 |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | note added (official) | Claude Code v2.1.337: `background: false` keeps a skill in the conversation |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Tejas Kumar (IBM) on capping tool results |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | uncledata on eval repeats and scorer audits; pstack's eval playbook |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | pstack's eval playbook and its prose-pruning rule |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Justin McCarthy (Diffusion) on re-testing loops and skills at each model release |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Matt Pocock's `handoff` skill: a handoff starts with the date and time, and the next agent re-checks state |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Tejas Kumar (IBM) on phases in fresh contexts |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | the SQLite release post (HackerNoon) |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Tejas Kumar (IBM): gates, phases and budgets stay in your own code |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Fidian: best-of-N against a weak grader inflates the pass rate |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | IBM Technology on choosing vibe or agentic coding by risk |

Diagrams changed by one node each on instructions, planning-and-specs, models-and-cost (each stays at 12 nodes) and skills-tools-mcp. Nothing was replaced, contested or retired, so `OVERVIEW.md` is unchanged.

**Files changed since 2026-W49:**

- Replaced when you sync: `harness/rules/claude-code.md`, `playbook/INDEX.md`, `playbook/README.md`, `playbook/SOURCES.md`, `playbook/topics/autonomy-and-safety.md`, `playbook/topics/context-and-memory.md`, `playbook/topics/instructions.md`, `playbook/topics/models-and-cost.md`, `playbook/topics/planning-and-specs.md`, `playbook/topics/review-and-testing.md`, `playbook/topics/skills-tools-mcp.md`, `playbook/topics/subagents-and-parallel.md`, `playbook/topics/team-and-sdlc.md`, `skills/fresh-review/SKILL.md`, `skills/record-evidence/SKILL.md`, `skills/record-evidence/profile-template.md`, `skills/record-evidence/sign-in.md`, `skills/slop-free-check/SKILL.md` (new), `skills/slop-free-check/references/channels.md` (new), `skills/slop-free-check/references/full-run.md` (new), `skills/slop-free-check/tools/tells.py` (new), `skills/slop-free-check/tools/test_tells.py` (new), `skills/supply-chain-3d-sim/SKILL.md`, `skills/supply-chain-3d-sim/references/client-value.md`, `skills/supply-chain-3d-sim/references/packaging-and-publishing.md`, `skills/supply-chain-3d-sim/scaffold/config/client.json`, `skills/supply-chain-3d-sim/scaffold/web/src/scenario.js`
- Merge by hand: `harness/settings.json`
- Not installed: `LICENSE`, `SECURITY.md` (new)

## 2026-W49 (2026-11-30 to 2026-12-06)

Parallel agents collide on shared code more than they announce, so work that may touch shared code goes to one agent or runs in sequence (Mediratta et al., Xu et al. and Li et al. on arXiv); whether agent teams at least save time is now contested (Li et al. against Paradigm 3); and Claude Code's worktrees docs give the base-branch and gitignored-file settings that parallel sessions need.

| Page | Change | Why |
| --- | --- | --- |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | rewritten | Mediratta et al., Xu et al. and Li et al. (arXiv): agents on shared code conflict even when they announce their files; coupled work goes to one agent or runs in sequence |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added (official, claude-code) | Claude Code's worktrees docs: set the worktree base to the current HEAD for unpushed work, and list gitignored files such as `.env` in `.worktreeinclude` |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | contested (re-check holds on quality) | Li et al. (arXiv) measured agent-chosen concurrency saving time on long coding tasks, against Paradigm 3 and Vals AI; Claude Code's agent-teams docs added |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | re-rated single → strong | Li et al. (arXiv): comparing alternative attempts beat a single attempt |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added (re-check holds) | OpenAI's Codex subagents docs keep the main agent as orchestrator on GPT-6.2 Sol |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | thebeach.dev, "Your agent team is not an org chart" |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added (re-check holds) | Drew Breunig on how contexts fail; Claude Code v2.1.333 and v2.1.334 compaction changes; Paradigm 3's rerun after a compaction bug |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Drew Breunig |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Hatchery's agent-memory benchmark (self-reported) |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Ryan McCue on agents writing formal proofs |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | PostgresAI's PGAIBench |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | PostgresAI's PGAIBench |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Brian Kennedy (ZoomInfo) on LLM judges, METR's incident-investigation note, and a cold-read review study (jonathannen.com) |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | GitHub's Copilot code review post (vendor-reported) |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Bas Nijholt on designing functions for AI, and Kamran Tahir on code mode |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Bas Nijholt |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Addy Osmani's skill evals: a description clause took a skill from 0 of 12 to 12 of 12 firing |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Brian Kennedy (ZoomInfo) and a state-of-AI-evaluation post (pengandy.com) |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Claude Code v2.1.335's harness and prompt audits |
| [Instructions](playbook/topics/instructions.md) | evidence added | Dwayne McDaniel (GitGuardian) on hooks against leaked secrets; Codex CLI 0.173.0 lets a failed hook block the tool |
| [Instructions](playbook/topics/instructions.md) | evidence added | Claude Code v2.1.335's prompt audit |
| [Instructions](playbook/topics/instructions.md) | evidence added | Anthropic's Rust migration post: an agent checked old code against a new rule and found more places |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added | Anthropic's Rust migration post on verification as the bottleneck |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | METR, PostgresAI and Dwayne McDaniel |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | METR's incident-investigation note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Claude Code v2.1.333 and v2.1.334: REVIEW.md read from the default branch and from folders |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Momentic's customer story on OpenAI's site |

Diagram redrawn on subagents-and-parallel only, the one page that gained a row; it stays at 12 nodes.

**Files changed since 2026-W48:**

- Replaced when you sync: `harness/rules/claude-code.md`, `playbook/GLOSSARY.md`, `playbook/INDEX.md`, `playbook/LICENSE.md`, `playbook/OVERVIEW.md`, `playbook/SOURCES.md`, `playbook/scripts/kb_check.py`, `playbook/topics/autonomy-and-safety.md`, `playbook/topics/context-and-memory.md`, `playbook/topics/instructions.md`, `playbook/topics/models-and-cost.md`, `playbook/topics/planning-and-specs.md`, `playbook/topics/review-and-testing.md`, `playbook/topics/skills-tools-mcp.md`, `playbook/topics/subagents-and-parallel.md`, `playbook/topics/team-and-sdlc.md`, `skills/arch-diagram/LICENSE` (new), `skills/arch-diagram/SKILL.md` (new), `skills/arch-diagram/examples/example-architecture.drawio` (new), `skills/arch-diagram/examples/example-deployment.drawio` (new), `skills/arch-diagram/examples/example-er.drawio` (new), `skills/arch-diagram/examples/example-flowchart.drawio` (new), `skills/arch-diagram/examples/example-layers.drawio` (new), `skills/arch-diagram/examples/example-sequence.drawio` (new), `skills/arch-diagram/examples/example-swimlane.drawio` (new), `skills/arch-diagram/examples/src/_common.py` (new), `skills/arch-diagram/examples/src/architecture.py` (new), `skills/arch-diagram/examples/src/deployment.py` (new), `skills/arch-diagram/examples/src/er.py` (new), `skills/arch-diagram/examples/src/flowchart.py` (new), `skills/arch-diagram/examples/src/layers.py` (new), `skills/arch-diagram/examples/src/sequence.py` (new), `skills/arch-diagram/examples/src/swimlane.py` (new), `skills/arch-diagram/references/layout-budget.md` (new), `skills/arch-diagram/references/library.md` (new), `skills/arch-diagram/references/primitives-core.md` (new), `skills/arch-diagram/references/rubric.md` (new), `skills/arch-diagram/references/style.md` (new), `skills/arch-diagram/references/type-architecture.md` (new), `skills/arch-diagram/references/type-deployment.md` (new), `skills/arch-diagram/references/type-er.md` (new), `skills/arch-diagram/references/type-flowchart.md` (new), `skills/arch-diagram/references/type-layers.md` (new), `skills/arch-diagram/references/type-sequence.md` (new), `skills/arch-diagram/references/type-swimlane.md` (new), `skills/arch-diagram/scripts/check_drawio.py` (new), `skills/arch-diagram/scripts/ddio.py` (new), `skills/arch-diagram/scripts/export.py` (new), `skills/arch-diagram/tests/test_arch_diagram.py` (new), `skills/fresh-review/SKILL.md`, `skills/motion-deck/references/engine.md`, `skills/motion-deck/references/pitfalls.md`, `skills/motion-deck/tools/shoot.py`, `skills/motion-deck/tools/test_tools.py`, `skills/ticket-ready/SKILL.md` (new)
- Merge by hand: `harness/settings.json`
- Not installed: `LICENSE`, `harness/README.md`, `sync.sh`, `tests/test_sync.py`

## 2026-W48 (2026-11-23 to 2026-11-29)

Passing tests are weak proof that a port is right, so treat the running old system as the spec (Anthropic's Rust migration, Tomassetti, AWS); on build and port tasks, agent teams buy speed, not quality (Paradigm 3, Vals AI); and telling a sandboxed agent what it may do, and to stop and report what it lacks, cut reaching outside to about 2% or less on current Claude models (Anthropic's Siren study).

| Page | Change | Why |
| --- | --- | --- |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (strong) | Anthropic's Rust migration post, Tomassetti and AWS: for a port, the running old system is the spec; compare behavior, not only tests |
| [Context and memory](playbook/topics/context-and-memory.md) | added (strong) | Paradigm 3 and Philipp Schmid: on long tasks, restart in a fresh session from a handoff file instead of compacting |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added (strong) | Paradigm 3 and Vals AI: agent teams finish sooner but don't score higher |
| [Instructions](playbook/topics/instructions.md) | added (official) | Anthropic's Siren study on Claude models: describe the sandbox and ask the agent to stop and report what it lacks; drop "search thoroughly" and broad-authority wording |
| [Instructions](playbook/topics/instructions.md) | added (official) | Anthropic's Opus 5 guide: lower effort doesn't shorten replies, a short instruction does; lead with the outcome |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (strong) | Ray Amjad, Armin Ronacher and RoboNuggets: at each model release, replay past tasks with harness parts removed |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (official) | Anthropic's skill guide, with RoboNuggets: write a skill from a finished, corrected session, then refine it after each use |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (official, claude-code) | Claude Ship docs and Anthropic's launch post: turn its agents on one at a time, spend capped, approvals in observe mode first |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added (re-check holds) | Im (arXiv, Nov 2026): an LLM judge passed forbidden writes that a rule check caught every time; Grab adds a production case |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added (re-check holds) | Claude Code's agent-teams docs ship a shared task list; Lance Martin (Anthropic) on 1,000 agents formalizing a proof |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Armin Ronacher, Philipp Schmid and nijho.lt |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Hugging Face's harness adapters |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Claude Code v2.1.331 and v2.1.332 plugin and skill changes |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Anthropic's Claude Platform talk and Lance Martin on shared memory for many agents |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added, dissent noted | iFood, Anthropic's Claude Platform talk and Ray Amjad; Amjad's dissent recorded in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | iFood |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Ray Amjad |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Anthropic's Rust migration post and nijho.lt |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Anthropic's Rust migration post and dltHub |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | OpenAI's production-monitoring post |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Will Larson (lethain.com) |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | OpenAI's security-review post |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | nijho.lt |
| [Instructions](playbook/topics/instructions.md) | evidence added | Philipp Schmid on what context files should hold |
| [Instructions](playbook/topics/instructions.md) | evidence added | Anthropic's Rust migration post on folding review misses into rules |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | OpenAI's production-monitoring post: investigations stay read-only, and a fix runs only after a person approves |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | OpenAI's production-monitoring post and Philipp Schmid |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Claude Code v2.1.332 |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Anthropic's Rust migration post and Ray Amjad |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | iFood and jurajb.dev on cost per task |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Quinn Slack (Amp) |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Grab and RoboNuggets |

Diagrams redrawn on the six pages that gained a row: planning-and-specs, context-and-memory, subagents-and-parallel, instructions, skills-tools-mcp and team-and-sdlc.

**Files changed since 2026-W46:**

- Replaced when you sync: `harness/.githooks/pre-commit`, `harness/AGENTS.md`, `playbook/GLOSSARY.md`, `playbook/INDEX.md`, `playbook/OVERVIEW.md`, `playbook/README.md`, `playbook/SOURCES.md`, `playbook/_templates/topic.md`, `playbook/scripts/kb_check.py`, `playbook/scripts/test_kb_check.py`, `playbook/topics/autonomy-and-safety.md`, `playbook/topics/context-and-memory.md`, `playbook/topics/instructions.md`, `playbook/topics/models-and-cost.md`, `playbook/topics/planning-and-specs.md`, `playbook/topics/review-and-testing.md`, `playbook/topics/skills-tools-mcp.md`, `playbook/topics/subagents-and-parallel.md`, `playbook/topics/team-and-sdlc.md`, `skills/fresh-review/SKILL.md`, `skills/fresh-review/tests/test_weakened_checks.py` (new), `skills/fresh-review/weakened-checks.py` (new), `skills/motion-deck/SKILL.md` (new), `skills/motion-deck/engine/bg-polyhedra.js` (new), `skills/motion-deck/engine/deck.css` (new), `skills/motion-deck/engine/deck.js` (new), `skills/motion-deck/engine/motion.js` (new), `skills/motion-deck/engine/widgets.js` (new), `skills/motion-deck/patterns/index.html` (new), `skills/motion-deck/references/design.md` (new), `skills/motion-deck/references/engine.md` (new), `skills/motion-deck/references/motion.md` (new), `skills/motion-deck/references/patterns.md` (new), `skills/motion-deck/references/pitfalls.md` (new), `skills/motion-deck/references/story.md` (new), `skills/motion-deck/references/verification.md` (new), `skills/motion-deck/scaffold/deck.css` (new), `skills/motion-deck/scaffold/deck.js` (new), `skills/motion-deck/scaffold/facts.json` (new), `skills/motion-deck/scaffold/index.html` (new), `skills/motion-deck/templates/outline.md` (new), `skills/motion-deck/templates/report.md` (new), `skills/motion-deck/tools/new_deck.py` (new), `skills/motion-deck/tools/serve.py` (new), `skills/motion-deck/tools/shoot.py` (new), `skills/motion-deck/tools/test_tools.py` (new), `skills/motion-deck/tools/vendor.py` (new), `skills/notebooklm-sources/SKILL.md`, `skills/record-evidence/SKILL.md` (new), `skills/record-evidence/profile-template.md` (new), `skills/record-evidence/sign-in.md` (new)
- Not installed: `.github/workflows/check.yml`

## 2026-W47 (2026-11-16 to 2026-11-22)

Running agents at scale moves the bottleneck to launches and merges: cap launches with a queue, concurrency limits, a budget and an auto-off, and run a merge queue (Harvey, Microsoft, Vorflux and OpenAI; strong).

| Page | Change | Why |
| --- | --- | --- |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | rewritten, re-rated opinion → single | Meta's per-action autonomy ladder: promote an action once its mistakes are cheap, caught and rare; Kormos's review stages back only the staged idea, so they sit in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | rewritten | Anthropic's always-on agents post adds a credential proxy outside the agent's environment |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added (single) | Konda: give each side effect an ID; never blindly retry a subagent that timed out after a write |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added (strong) | Wang (Harvey), Konda, Sankar and OpenAI DevDay: cap launches with a queue, concurrency limits, a budget and auto-off |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added (strong) | Anthropic always-on post and Wang (Harvey): a durable event queue deduped by source ID; a repeat alert joins the open task |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Always-on post's memory layout: an index loads every run, notes on demand |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | OpenAI (Codex) keeps a work log through AGENTS.md; Anthropic says to save before compaction |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added (re-check holds) | Meta scores, promotes and retires memory entries; ends with a Re-checked Nov 2026 line |
| [Context and memory](playbook/topics/context-and-memory.md) | added (single) | Konda: tag shared facts with source and as-of time; agents reading the same context aren't independent |
| [Instructions](playbook/topics/instructions.md) | evidence added | Huntley removes the dangerous capability instead of writing a rule against it |
| [Instructions](playbook/topics/instructions.md) | added (strong) | Joshi (Robinhood) and Douglas: log reviewer pushback and fold the misses into rules or a skill |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Bhardwaj counts turns and correct answers; incident.io tracks cost per effort point and Opus 5 → 5.5 cost per engineer |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added | AWS: spec plus fidelity tests rebuilt an emulator in about 2 hours instead of about 4 months |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (single) | Kotyal: check spec rules against each other; flag rules whose repeated readings diverge |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (strong) | Kotyal and Debois: ask for decisions as 2–3 options with a default |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (official, codex) | OpenAI for Codex (GPT-6 Sol and Astra): give a long run the goal, trade-offs and done check, not steps |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | OpenAI DevDay: long runs worked because the agent had end-to-end tests and a done condition |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Sankar and the Antigravity /swarm docs: a reviewer or verifier on a different model |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Orlanski: 73–100% of solutions reimplemented library code across 12 models; AST-grep slop rules |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Robinhood measures misses (about 2%) and false escalations |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added, re-rated single → strong | Sankar and Wills also ask for recorded proof of the feature |
| [Review and testing](playbook/topics/review-and-testing.md) | added (strong) | Robinhood and AWS: deterministic checks settle facts; the review agent does judgment and is told what CI covers |
| [Review and testing](playbook/topics/review-and-testing.md) | added (single) | Chin: check "tests passed" claims against the command log; write the PR from the log |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | OpenRouter (Sonnet 5.5): CLI 1,421 tokens, skill 3,315, 46 MCP tools 59,417 |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | rewritten, re-rated single → strong | Bhardwaj measured pipe patterns in session logs; replay them as tests; back up the sessions before the 30-day cleanup |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | OpenRouter: Tool Search halved Sonnet 5.5's input but raised Haiku 5.5's |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (strong) | Bhardwaj: a stale flag in a skill was still used in 95 of 95 searches |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (strong) | Bhardwaj and OpenRouter: fail loudly, print little by default, cap result size |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (single) | Ben Chaim (Zenity): vet third-party skills like dependencies (installs, remote prompts, hooks, sandbox) |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | rewritten | OpenAI (Codex), Antigravity docs and Debois: one independent task per agent; tightly coupled work stays in one agent |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | OpenAI's scheduled follow-up in the same thread; Meta's scheduled health check |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | OpenAI for Codex: the main thread orchestrates and subagents do the slow fixing; in the note only, as it backs the orchestration, not the rest of the row |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added (single) | Konda: typed subagent status (done, partial, stale, unknown) with evidence, checked in code |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Robinhood: a protected class only a human approves; about 60% of data PRs merge with no human review (self-reported) |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added, re-rated opinion → strong | Debois: review depth by risk, plus cheap rollback |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (strong) | Sankar and Wang (Harvey): merging is the next bottleneck; run a merge queue and track merge time |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (strong) | Wang (Harvey) and OpenAI: the agent reads CI and review feedback on its PR and fixes until merge-ready |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (single) | incident.io via The Pragmatic Engineer: new engineers keep agent use light in their first month |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Saraev: hand off only what you can check faster than doing it yourself; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | YC Paper Club approves database writes as one bulk plan and saw reviewers drift into rubber-stamping; OpenAI raised Codex Security's auto-patching step by step; in the note, as neither names when to promote |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Hallie: cloud sessions hold no .env, SSH keys or GitHub token; Amjad's secret-box mod is in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Hallie: Claude Code's sandbox has the operating system enforce file and host limits, child processes included |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Amjad: before fanning a codebase-wide job out, the agent confirms its criteria, runs a small sample and reports the full-run cost; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added (official, claude-code) | Anthropic's auto mode article and permission docs: use auto mode, with deny rules for what must never happen; in its study, testers caught 13.6% of planted dangerous commands and auto mode blocked 89% |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Buykin (Maersk): in production the runtime picks the few facts the model sees, and the model passes handles to large data; in the note |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Buykin keeps two kinds of memory file, what happened and what is true now; in the note |
| [Instructions](playbook/topics/instructions.md) | evidence added | Hallie: CLAUDE.md holds only what Claude can't see in the code |
| [Instructions](playbook/topics/instructions.md) | evidence added | Claude Code's hooks docs: a blocking hook exits 2, and exit 1 lets the action go ahead; Buykin broke prose sentences on purpose and almost no test turned red; in the note |
| [Instructions](playbook/topics/instructions.md) | evidence added | Hallie drops Important and Never emphasis; Anthropic's API talk re-evaluates the harness at each model change; in the note |
| [Instructions](playbook/topics/instructions.md) | rewritten | Lloyd (Warp), Duolingo, Khan (Cline) and YC Paper Club log agent failures, not only reviewer pushback, and fold the repeats into rules, skills or tools, grouped across many runs |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Lloyd (Warp) replays your own past tasks across models, in an LLM-judged demo in Warp's own product; Anthropic's API talk: cost per task, and caching first; Khan grades turns, tokens and latency |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Anthropic's API talk: run your own evals before adopting each effort or thinking setting |
| [Models and cost](playbook/topics/models-and-cost.md) | added (official, claude-code) | Anthropic for Claude Code: start most work on Opus 5.5 at medium and raise effort before switching model; Fable 5.2 takes open-ended work, Sonnet 5.5 scoped tasks |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added | Hallie: say what done looks like, and split the work into tasks with their own tests |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added | Saraev, argued: ask why the plan will fail, and run a pre-mortem; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Amjad keeps verifier agents for work at the edge of the model's ability; in the note. The Anthropic post he builds on is over six months old, so it changes nothing |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Hallie: a separate Claude session reviews every PR; Amjad gives the reviewer only the spec and the diff; Buykin's checklist reviewer never sees the author's reasoning |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Duolingo's judge agent rejects production edits and deleted or disabled tests; Buykin makes every new check fail once; YC Paper Club caught an eval run that cheated |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Duolingo: agents need the project's build and lint tools to check their work locally; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Lloyd (Warp), argued: agents should produce evidence from the user's side; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Hallie asks Claude to show the actual output; in the note, as it backs seeing real output, not the command-log check |
| [Review and testing](playbook/topics/review-and-testing.md) | added (single) | Amjad: send review and verifier findings back to the builder that wrote the change, with capped rounds; his 38% saving is self-reported |
| [Review and testing](playbook/topics/review-and-testing.md) | added (official, codex) | OpenAI for Codex Security: scope each scan, keep a shared knowledge base, commit a security.md per component, and run verify-fix before merging |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | YC Paper Club keeps the harness thin and large data in a REPL; Amjad on Claude Code's Code Mode, with self-reported figures; the Code Mode docs are in the note |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Buykin replays frozen real tasks through the old and new versions after an agent refactor; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Amjad: fan out only on independent work; his own Opus 5.5 trials and OpenAI's per-part Codex Security scanners are in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Buykin (Maersk): when agents keep taking the same path, make it one workflow tool and cut the prose to the decisions |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Saraev, argued: write a resume note before switching runs, and keep at most two open; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added (strong) | Anthropic on folding subagents (Oct 2026) and its multiagent research (Aug 2026), plus Amjad's persona trial: split subagents by context, never by team, role or persona |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added (strong) | Anthropic's Frontier Red Team (Aug 2026): a coordinating swarm found 266 vulnerabilities where a fixed fan-out found 21, and the two overlap little |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Hallie's team at Anthropic: no human, one or two reviewers by risk |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Duolingo routes CI failures by kind, and closes a PR after five fix attempts |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (single) | Duolingo: assign each agent-written test PR to the top git-blame contributor of the file it tests, and auto-merge on approval |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | rewritten (official, claude-code) | Claude Code's hooks docs and Anthropic's always-on agents post: in an unattended `claude -p` run, a PreToolUse hook can return `defer` until a person answers; Claude Code v2.1.327 and v2.1.330 tighten reads outside the project and `rm` near root or home |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | rewritten, re-rated single → strong | OpenAI on its Agents API and Martin join Konda: a missing result doesn't mean the action failed, so check the real state before any retry |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Thomson Reuters' gates on its security-fix agents; Martin; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | OpenAI's success rates by task type, and the Claude Code team's chaos loop, which split reversible from irreversible actions; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Delimarsky (MCP): short-lived workload credentials instead of long-lived keys; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | OpenAI's Codex sandbox post: code planted in a writable package folder later runs outside the sandbox |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Codex sandbox post: an OS sandbox with the network off and a domain proxy that holds unknown hosts for approval |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | The Claude Code team: Code Review reads REVIEW.md from the base branch |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | The Claude Code team's chaos loop and what it cost, and OpenAI's long runs; in the note |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Claude Code v2.1.327: auto mode ignores allow rules that would run any package; in the note |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Zechner and Ronacher (Pi): a stale count in an agent's own notes misled later runs; in the note |
| [Instructions](playbook/topics/instructions.md) | evidence added | Tan and Thomson Reuters; Claude Code's hooks docs: a crashing hook lets the action through unless `onFailure: block`, which v2.1.329 extends to Code Mode; the Claude Code team runs new gates in observe mode first |
| [Instructions](playbook/topics/instructions.md) | evidence added (re-check holds) | OpenAI's GPT-6.2 guide: revisit old instructions when migrating; Kundel and Guo (OpenAI); ends with a Re-checked Nov 2026 line |
| [Instructions](playbook/topics/instructions.md) | evidence added | The Claude Code team and Perplexity write a rule only after a second occurrence; OpenAI's daily log-scanning agent; Pocock's retro |
| [Instructions](playbook/topics/instructions.md) | added (strong) | Tan (SpaceXSI) bans agent-written comments by lint; Pocock's audit found many new lines were comments that justify workarounds |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Runta, Everett (DeepLearning.AI), Amplitude and OpenAI on caching for GPT-6.2 |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Kundel and Guo (OpenAI) on reasoning effort in Codex |
| [Models and cost](playbook/topics/models-and-cost.md) | evidence added | Edgee; in the note |
| [Models and cost](playbook/topics/models-and-cost.md) | added (official, codex) | OpenAI's Ultrafast post: low reasoning for small hot-reloaded UI edits; it barely helps when builds and tests dominate |
| [Models and cost](playbook/topics/models-and-cost.md) | added (official, codex) | Codex changelog and OpenAI's GPT-6.2 launch: GPT-6.2 Sol by default, Astra for the hardest changes |
| [Planning and specs](playbook/topics/planning-and-specs.md) | evidence added (re-check holds) | OpenAI's GPT-6.2 guide gives the same advice for GPT-6.2 Sol and Astra; ends with a Re-checked Nov 2026 line |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (strong) | Zechner and Ronacher (Pi) have the agent write about ten API versions; Pocock has a subagent build two or three prototypes |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added (strong) | Yan (Cognition), Willison, the Claude Code team's chaos loop and Amjad: a measurable goal, the tools to measure it, and written invariants |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | OpenAI and Lovable; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Mozilla, Johnson (Google DeepMind), Zechner and Ronacher, Data Mozart, and the Claude Code team on flaky tests |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Mozilla and Tan; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | rewritten, re-rated single → strong | Cognition runs every service locally under Docker Compose with third-party services mocked, beside Kanat-Alexander's in-memory fakes |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Block's offline review corpus, OpenAI's incident backtests and CodeRabbit |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | Ramp, Tan and the Claude Code team; in the note |
| [Review and testing](playbook/topics/review-and-testing.md) | rewritten, re-rated single → strong | Chin, Johnson (Google DeepMind) and Everett: check every "done" claim against what ran; OpenAI notes GPT-6.2 can leave out blockers, and Mozilla keeps a blockers file |
| [Review and testing](playbook/topics/review-and-testing.md) | evidence added | OpenAI's Codex Security PR-review walkthrough: re-review after each fix |
| [Review and testing](playbook/topics/review-and-testing.md) | added (strong) | Block (more specialist reviewers raised high-severity recall), Zechner and Ronacher, and OpenAI's performance team; the Claude Code team argues for one tuned reviewer, noted |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Subedi on the cost of MCP tool definitions; Claude Code v2.1.323; in the note |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Runta and OpenAI: harness changes behave differently per model; in the note |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (strong) | Google (Cloud Databases), Voss (Arize), Stripe and Petrov: grade evals on the end state with deterministic checks first |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added (strong) | Petrov (Intel), Google and Stripe: ablate each skill, keep the exact details the model gets wrong |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | OpenAI and Replit; Claude Code v2.1.323; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | OpenAI and Thomson Reuters; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Lovable forks its sandbox copy-on-write for parallel attempts; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Lovable; in the note |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Replit's measured swarms; in the note |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Mozilla, CodeRabbit and OpenAI; in the note |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | Zechner and Ronacher, Pocock and ArtCraft; in the note |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | rewritten, re-rated single → strong | Katz, Cognition and Amjad: a bug report starts an agent chain; the deploy watcher, backed by Katz alone, moved to the note |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | evidence added | OpenAI and Thomson Reuters; in the note |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (strong) | Feldman (Delta), Ramp and Lloyd (Warp): link each agent PR and handoff to the session that produced it |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added (strong) | Pocock, Ramp and Lloyd: one versioned repo holds the team's agent setup |

Eight of the nine pages got new diagrams; the models page's diagram still fits.
On Thursday the models page's diagram changed too, and five others.
On Sunday seven pages got new diagrams: autonomy, instructions, models, planning, review, skills and team.

## 2026-W46 (2026-11-09 to 2026-11-15)

Running many builders: talk to one manager session that writes no code, poll builders on a schedule, and let one merge-queue agent own shared numbers such as migration IDs (Carson, single source).

| Page | Change | Why |
| --- | --- | --- |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added | Carson: one manager session that never writes code; cap its builders at what you can follow (5 to 25) |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added | Carson: a merge-queue agent coordinates migration numbers and merge order across parallel PRs |
| [Review and testing](playbook/topics/review-and-testing.md) | added | Carson: each builder attaches a recording with test results, and a human watches it full screen before approving |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Carson polls builders with a 15-minute scheduled job because the manager is not deterministic |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Carson caps review loops at three, then escalates to the manager, then a human |
| [Instructions](playbook/topics/instructions.md) | re-rated | the makers' own guides say it of their own models (Anthropic's for Claude Opus 4.5 and later, OpenAI's for GPT-6 Astra) |
| [Instructions](playbook/topics/instructions.md) | re-rated | the Claude Code docs recommend one shared AGENTS.md, and the Codex docs say how Codex reads it |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | re-rated | Anthropic's skill guide says what OpenAI's post says, each for its own agent's skills |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | evidence added | Anthropic's skill guide: test a skill on every model you will run it with |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added | Claude Code v2.1.325: sandboxed Bash, skills with allowed-tools or hooks, and read-only git outside the project now ask, so grant each by name |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added | Claude Code docs, v2.1.323 and v2.1.325: write `Bash(ls *)`, not `Bash(ls*)`, which also matches `lsof` |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Claude Code v2.1.321: in auto and bypass modes only deny rules hold for mods Claude writes |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Codex 0.169.0: `codex exec` loads no project config or MCP servers in an untrusted directory |
| [Context and memory](playbook/topics/context-and-memory.md) | added | Anthropic's memory post, one measured result: a scheduled pass that rereads session logs and corrects notes (13% to 48%, Opus 5, not coding) |
| [Context and memory](playbook/topics/context-and-memory.md) | re-rated | Anthropic's memory post agrees with Martinez: keep task state out of long-term memory |
| [Context and memory](playbook/topics/context-and-memory.md) | evidence added | Anthropic's memory post; Claude Code loads only the first 200 lines or 25 KB of MEMORY.md |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Claude Code v2.1.323: `git worktree` commands fail inside the Bash sandbox, so use a plain clone there |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added | Storybook 11: the agent looks up existing components before building one, then tests each story |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added | Goedecke: agents reach for regex where a model call fits when designing LLM features |
| [Instructions](playbook/topics/instructions.md) | evidence added | on re-check, Claude Code's docs still say to cut /init output and keep only what Claude can't discover, and a July 2026 study again finds no correctness gain from context files |
| [Instructions](playbook/topics/instructions.md) | rewritten | on re-check, narrowed to what the measured result and Claude Code's docs both support: stronger wording or moving a rule doesn't make it hold; whether shorter files help moves to its own row |
| [Instructions](playbook/topics/instructions.md) | added | Anthropic, for Claude Code: concrete rules and a CLAUDE.md under 200 lines are followed more consistently; contested by a measured result |

The subagents and review pages got new diagrams on Tuesday, and the autonomy, context, planning and skills pages on Sunday. The review page has `last_reviewed: 2026-11-10`, the instructions page, re-checked on 2026-11-13, has that date, and the five pages changed on Sunday have 2026-11-15.

**Files changed since the first release:**

- Replaced when you sync: `harness/.githooks/pre-commit`
- Merge by hand: `harness/.gitignore`
- Not installed: `.github/workflows/check.yml`, `harness/README.md`, `sync.sh` (new), `tests/test_sync.py` (new)

## 2026-W45 (2026-11-02 to 2026-11-08)

The playbook's first version: 33 practices on 9 pages; the best-evidenced say cut what agents can discover, enforce must-hold rules in code, and make checks hard to game.

| Page | Change | Why |
| --- | --- | --- |
| [Instructions](playbook/topics/instructions.md) | added | Two studies of instruction files, Anthropic and OpenAI prompting guides, Katz, Claude Code and Codex docs |
| [Planning and specs](playbook/topics/planning-and-specs.md) | added | Microsoft's spec rule, Kormos, Stewart (Every), Congdon; RoboNuggets as support |
| [Context and memory](playbook/topics/context-and-memory.md) | added | Vercel and Next.js evals, Anthropic's context-engineering post, Martinez |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added | Microsoft, Stewart, Kormos, Rosen, Saraev |
| [Skills, tools and MCP](playbook/topics/skills-tools-mcp.md) | added | Framer, Schmid, Katz, Alderson, Factory, OpenAI |
| [Review and testing](playbook/topics/review-and-testing.md) | added | Three studies (self-correction, self-preference, ImpossibleBench), Kormos, Kanat-Alexander, Saraev, Microsoft, PostHog |
| [Models and cost](playbook/topics/models-and-cost.md) | added | Katz and Vals AI (both vendor-reported), Alderson; the Jev demo as capped support |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | added | Kormos, Microsoft, Martinez, Katz, Kanat-Alexander, an independent Codex red-team, Saraev, Cramer, GitInject |
| [Team and SDLC](playbook/topics/team-and-sdlc.md) | added | Kormos, Saarinen, Microsoft, Kanat-Alexander, Katz |
