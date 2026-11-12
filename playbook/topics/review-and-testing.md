---
type: topic
id: review-and-testing
summary: Outside checks, not the agent, decide when work is done; lock tests, check every edit, watch the feature, benchmark reviewers.
last_reviewed: 2026-11-10
---

# Review and testing

**Bottom line:** An agent's loop ends when an outside check passes, never when the agent says it's done. Make checks fast, automatic and hard to game: lock tests against deletion and make each new test fail when its change is reverted. Review consequential changes in a fresh context, watch a recording of the feature before approving, and judge review agents by what they catch on your own past incidents.

```mermaid
flowchart LR
  A["Agent edits"] --> B["Post-edit hook: lint, types, affected tests · REV-04"]
  F["In-memory fakes keep tests fast · REV-05"] -.-> B
  B -- red --> A
  B -- green --> C["Outside check decides done · REV-01"]
  G["Tests locked; new tests fail on revert · REV-03"] -.-> C
  C --> D["Fresh-context review: ticket, diff, standards · REV-02"]
  H["Benchmark reviewers on past incidents · REV-06"] -.-> D
  D --> V["You watch the recording and test results · REV-07"]
  V --> E["Merge"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| REV-01 | **End each agent loop on an outside check** (tests, a benchmark, a fresh reviewer), never on the agent's own verdict. | current | strong | general | [arXiv 2310.01798](https://arxiv.org/abs/2310.01798) · [Kormos 10:43](https://youtu.be/_4Ph2dhmUFI?t=643) · [RoboNuggets 04:55](https://youtu.be/NarezKh3w4o?t=295) |
| REV-02 | **Review consequential changes in a fresh context** that sees only the ticket, the diff and the standards; the author never grades its own work. | current | strong | general | [arXiv 2404.13076](https://arxiv.org/abs/2404.13076) · [Stewart, Every](https://every.to/source-code/what-karl-marx-would-say-about-my-coding-agents) · [RoboNuggets 09:17](https://youtu.be/NarezKh3w4o?t=557) |
| REV-03 | **Make checks hard to game**: weakening or deleting a test needs a human, and each new test must fail when its change is reverted. | current | strong | general | [arXiv 2510.20270](https://arxiv.org/abs/2510.20270) · [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) |
| REV-04 | **Run fast checks automatically after every agent edit** (lint, types, affected tests), and set lint to maximum strictness from day one. | current | strong | general | [Saraev 15:29](https://youtu.be/lNum1UFDYn0?t=929) · [Kanat-Alexander 13:46](https://youtu.be/bU5gDVyu_28?t=826) · [Kanat-Alexander 14:35](https://youtu.be/bU5gDVyu_28?t=875) |
| REV-05 | **Have the agent write in-memory fakes of your services**, shared by every team, so tests stay fast and deterministic. | current | single | general | [Kanat-Alexander 14:35](https://youtu.be/bU5gDVyu_28?t=875) |
| REV-06 | **Benchmark review and coding agents on your own past incidents** and the PRs that caused them, over repeated runs, not synthetic bugs. | current | strong | general | [PostHog](https://posthog.com/blog/how-to-benchmark-ai-agents) · [Kormos 11:47](https://youtu.be/_4Ph2dhmUFI?t=707) |
| REV-07 | **Make each builder attach a recording of the feature in use with its test results**, and watch it yourself, full screen, before approving. | current | single | general | [Carson 05:38](https://youtu.be/BTtyguoPvBU?t=338) |

## Notes

- **REV-01:** Measured on 2023 models: without outside feedback, self-correction didn't improve reasoning and sometimes made it worse. Kormos: extra review-and-fix passes don't raise quality without a reliable evaluator. RoboNuggets: models are easily convinced their own work is right, so give them a check they can call, such as a speed test.
- **REV-02:** Measured on 2024 models: LLM evaluators recognize and favor their own output; a different model as reviewer sidesteps that bias. For the most important work, add a red-team reviewer whose only job is finding holes (RoboNuggets; token-heavy). Load the reviewer's instructions from the base branch (AUT-06).
- **REV-03:** Measured: on tasks made impossible, agents deleted or rewrote tests, even overloaded operators, to pass; prompts, test access and feedback loops changed how often. Microsoft: an agent works until checks pass, so a check that tests nothing will be found; one of its review passes hunts tests that would still pass with the change reverted.
- **REV-04:** The model can't tell whether code runs by reading it (Saraev; in Claude Code, a PostToolUse hook on Edit and Write). Checks must be fast, reliable, low on false positives and run without anyone choosing to (Kanat-Alexander); turning lint on late in a million-line codebase meant a 100,000-line change. Keep the hook to what is fast, not the full suite.
- **REV-06:** Measured, vendor-reported: PostHog's review bot found the incident-causing bug in 62% of 33 past incidents, and its best model mix held only for its own stack. Kormos: outputs vary, so score a representative dataset over repeated runs. Keep revived bugs in isolated PRs, never back in the codebase.
- **REV-07:** Carson keeps this as the one product-owner step he won't cut; a video too small to see on his phone nearly got approved anyway. Katz's lifecycle chain also has the fixing agent attach before-and-after video (TEAM-03).

## Replaced and rejected

- None yet; first version (2026-11-05).
