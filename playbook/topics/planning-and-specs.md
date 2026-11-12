---
type: topic
id: planning-and-specs
summary: Write a short spec before any code, size it to how novel the work is, and review the plan before the diff.
last_reviewed: 2026-11-05
---

# Planning and specs

**Bottom line:** No code without a short written spec: what the change does, how you'll know it works, and what it must not break. Spend the detail where the software is novel; well-trodden software needs a few sentences. Review the plan, not just the finished diff.

```mermaid
flowchart TD
  A["Request"] --> B["Spec: what it does, how you'll know, what must not break · PLN-01"]
  B --> C{"Well-trodden software?"}
  C -- yes --> D["A few sentences are enough · PLN-03"]
  C -- no --> E["Detail, checkpoints and steering · PLN-03"]
  E --> F{"Must you understand the design?"}
  F -- yes --> G["Second agent critiques the plan · PLN-02"]
  F -- no --> H["Build"]
  D --> H
  G --> H
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| PLN-01 | **No code without a short written spec**: what the change does, how you'll know it works, what it must not break. | current | strong | general | [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) · [Kormos 10:43](https://youtu.be/_4Ph2dhmUFI?t=643) · [RoboNuggets 05:55](https://youtu.be/NarezKh3w4o?t=355) |
| PLN-02 | **Review the plan before the diff**: read it yourself, then have a second agent critique it before any code is written. | current | single | general | [Stewart, Every](https://every.to/source-code/what-karl-marx-would-say-about-my-coding-agents) |
| PLN-03 | **Size the spec to novelty**: a few sentences for well-trodden (interpolative) software; detail, checkpoints and steering for software unlike anything public. | current | opinion | general | [Congdon](https://benjamincongdon.me/blog/2026/11/02/Interpolative-Software/) |

## Notes

- **PLN-01:** Microsoft's Copilot Cowork team made it a standing rule after vague requests produced plausible code that did the wrong thing; many of its specs start spoken, an agent drafts them and a person edits. Kormos: define what good looks like before adding loop iterations. RoboNuggets, summarizing an Anthropic engineer: ask for the outcome, not the next task, and for the outside check that proves it.
- **PLN-02:** Stewart develops each plan with a model, reviews it himself and has another agent review it; only then is the work split into parallel chunks (SUB-01).
- **PLN-03:** The test: how much information must the prompt carry to get what you want? Congdon finds Opus 5.5 strongest at interpolative work; recheck per model.

## Replaced and rejected

- *Stretch targets, pushing the agent past its own 'impossible'* (RoboNuggets [04:55](https://youtu.be/NarezKh3w4o?t=295), rejected 2026-11-05): agents facing impossible targets edit the tests instead of reporting (REV-03).
