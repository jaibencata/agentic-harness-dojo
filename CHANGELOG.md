# Changelog

What changed in the playbook each week: practices added, rewritten or replaced,
and new evidence. Each row links to the page it changed in [playbook/](playbook/INDEX.md).
From 2026-W46 on, each week that was published lists the files that changed since
the copy published before it, grouped by what [sync.sh](harness/README.md#install)
does with them. README.md and this file change every week, so they aren't listed.

## 2026-W46 (2026-11-09 to 2026-11-15)

Running many builders: talk to one manager session that writes no code, poll builders on a schedule, and let one merge-queue agent own shared numbers such as migration IDs (Carson, single source).

| Page | Change | Why |
| --- | --- | --- |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added | Carson: one manager session that never writes code; cap its builders at what you can follow (5 to 25) |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | added | Carson: a merge-queue agent coordinates migration numbers and merge order across parallel PRs |
| [Review and testing](playbook/topics/review-and-testing.md) | added | Carson: each builder attaches a recording with test results, and a human watches it full screen before approving |
| [Subagents and parallel work](playbook/topics/subagents-and-parallel.md) | evidence added | Carson polls builders with a 15-minute scheduled job because the manager is not deterministic |
| [Autonomy and safety](playbook/topics/autonomy-and-safety.md) | evidence added | Carson caps review loops at three, then escalates to the manager, then a human |

The subagents and review pages got new diagrams. All three changed pages have `last_reviewed: 2026-11-10`.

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
