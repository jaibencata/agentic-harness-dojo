# Changelog

What changed in the playbook each week: practices added, rewritten or replaced,
and new evidence. Practice IDs refer to the rows in [playbook/](playbook/INDEX.md).

## 2026-W46 (2026-11-09 to 2026-11-15)

Running many builders: talk to one manager session that writes no code, poll builders on a schedule, and let one merge-queue agent own shared numbers such as migration IDs (Carson, single source).

| ID | Change | Why |
| --- | --- | --- |
| SUB-04 | added | Carson: one manager session that never writes code; cap its builders at what you can follow (5 to 25) |
| SUB-05 | added | Carson: a merge-queue agent coordinates migration numbers and merge order across parallel PRs |
| REV-07 | added | Carson: each builder attaches a recording with test results, and a human watches it full screen before approving |
| SUB-02 | evidence added | Carson polls builders with a 15-minute scheduled job because the manager is not deterministic |
| AUT-01 | evidence added | Carson caps review loops at three, then escalates to the manager, then a human |

The subagents and review pages got new diagrams. All three changed pages have `last_reviewed: 2026-11-10`.

## 2026-W45 (2026-11-02 to 2026-11-08)

The playbook's first version: 33 practices on 9 pages; the best-evidenced say cut what agents can discover, enforce must-hold rules in code, and make checks hard to game.

| ID | Change | Why |
| --- | --- | --- |
| INS-01 to INS-04 | added | Two studies of instruction files, Anthropic and OpenAI prompting guides, Katz, Claude Code and Codex docs |
| PLN-01 to PLN-03 | added | Microsoft's spec rule, Kormos, Stewart (Every), Congdon; RoboNuggets as support |
| CTX-01 to CTX-02 | added | Vercel and Next.js evals, Anthropic's context-engineering post, Martinez |
| SUB-01 to SUB-03 | added | Microsoft, Stewart, Kormos, Rosen, Saraev |
| SKL-01 to SKL-04 | added | Framer, Schmid, Katz, Alderson, Factory, OpenAI |
| REV-01 to REV-06 | added | Three studies (self-correction, self-preference, ImpossibleBench), Kormos, Kanat-Alexander, Saraev, Microsoft, PostHog |
| MOD-01 to MOD-02 | added | Katz and Vals AI (both vendor-reported), Alderson; the Jev demo as capped support |
| AUT-01 to AUT-06 | added | Kormos, Microsoft, Martinez, Katz, Kanat-Alexander, an independent Codex red-team, Saraev, Cramer, GitInject |
| TEAM-01 to TEAM-03 | added | Kormos, Saarinen, Microsoft, Kanat-Alexander, Katz |
