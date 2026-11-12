---
type: topic
id: subagents-and-parallel
summary: One task, spec and repo copy per agent; one manager session you talk to; workflow in code; a merge queue owns shared numbers.
last_reviewed: 2026-11-10
---

# Subagents and parallel work

**Bottom line:** Parallel agents work when each has one task, one spec and its own copy of the repo. Talk to one manager session that writes no code, and keep as many builders as you can follow. The order of steps, the gates, the retries, the polling and the definition of done belong in a script or schedule, not in an agent's prompt. Several attempts at a hard task pay off only when a reliable check picks the winner, and one merge-queue agent owns what parallel PRs share.

```mermaid
flowchart LR
  A["You"] --> M["Manager session; writes no code · SUB-04"]
  S["Scheduled job: manager reads every builder · SUB-02"] -.-> M
  M --> B["Script or state machine: order, gates, retries · SUB-02"]
  B --> C["Builder: one task, one spec, own worktree · SUB-01"]
  B --> D["Builder: one task, one spec, own worktree · SUB-01"]
  B --> E{"Hard task with a reliable check?"}
  E -- yes --> F["N attempts in parallel; keep the one that passes · SUB-03"]
  C --> G["Checks, then a separate reviewer · REV-02"]
  D --> G
  F --> G
  G --> Q["Merge-queue agent: shared numbers, merge order · SUB-05"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| SUB-01 | **Give each parallel agent one task, one spec and its own copy of the repo**, rather than one broad agent doing everything. | current | strong | general | [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) · [Stewart, Every](https://every.to/source-code/what-karl-marx-would-say-about-my-coding-agents) |
| SUB-02 | **Put the workflow in code**: a script or state machine owns order, gates, retries and done-criteria; agents adapt only inside each step. | current | strong | general | [Kormos 03:48](https://youtu.be/_4Ph2dhmUFI?t=228) · [Rosen](https://x.com/JoshARosen/status/2117687393213932003) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208) |
| SUB-03 | **For hard tasks with a reliable check, run several attempts in parallel** and keep only the one that passes its check. | current | single | general | [Saraev 21:37](https://youtu.be/lNum1UFDYn0?t=1297) |
| SUB-04 | **Run builders through one manager session that never writes code**: you talk only to it, and cap its builders at what you can follow. | current | single | general | [Carson 01:56](https://youtu.be/BTtyguoPvBU?t=116) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208) |
| SUB-05 | **Give one merge-queue agent the shared sequences of parallel PRs**, such as database migration numbers, and let it order the merges. | current | single | general | [Carson 08:43](https://youtu.be/BTtyguoPvBU?t=523) |

## Notes

- **SUB-01:** Microsoft grew from one agent to many this way (vendor-reported: 1,211 pull requests in one day). Stewart splits a reviewed plan into parallel chunks and merges only after checks and a separate agent's approval. In Claude Code, a worktree per subagent gives each its own copy.
- **SUB-02:** Kormos (Coinbase): a gated workflow keeps required checks in place while independent reviews run in parallel. A rule in code can't be talked around; a rule in a prompt can (INS-02). Carson: a scheduled job, every 15 minutes, makes his manager read every builder, because the manager itself is not deterministic.
- **SUB-03:** Costs N times the tokens and is only as good as the check (REV-01); Saraev finds one passing run in three is enough.
- **SUB-04:** Carson (Untangle, on Devin) runs about 20 builders per manager through a ticket board, mostly by voice; 5 to 25 works, and the limit is how much status he can absorb, not compute. Builder review loops are capped (AUT-01).
- **SUB-05:** Carson's parallel PRs kept colliding on database migration numbers until one merge-queue session coordinated them.

## Replaced and rejected

- None yet; first version (2026-11-05).
