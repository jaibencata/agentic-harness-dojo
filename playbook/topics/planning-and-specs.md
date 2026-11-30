---
type: topic
id: planning-and-specs
summary: Write a short spec before any code, check its rules against each other, size it to how novel the work is, and review the plan first.
last_reviewed: 2026-11-29
---

# Planning and specs

**Bottom line:** No code without a short written spec: what the change does, how you'll know it works, and what it must not break, with its rules checked against each other before the agent starts; for a port, the running old system is the spec, judged on real inputs, not on the ported tests. Spend the detail where the software is novel; well-trodden software needs a few sentences, and a long run needs a measurable goal, the tools to measure it and the trade-offs, not the steps. Have agents put each open decision to you as a few concrete options with a default, or build several variants of an open design to compare. Review the plan, not just the finished diff, and check the design of any feature that calls an LLM yourself.

```mermaid
flowchart TD
  A["Request; a port's spec is the old system · PLN-10"] --> B["Spec: what it does, how you'll know, what must not break · PLN-01"]
  B --> K["Check its rules against each other; flag diverging readings · PLN-05"]
  K -. ambiguity .-> P["Ask: two or three options with a default · PLN-06"]
  K --> C{"Well-trodden software?"}
  C -- yes --> D["A few sentences are enough · PLN-03"]
  C -- no --> E["Detail, checkpoints, a plan a second agent critiques · PLN-03, PLN-02"]
  D --> I{"Does the feature call an LLM?"}
  E --> I
  I -- yes --> J["You check the design: no regex where a model call fits · PLN-04"]
  I -- no --> H["Build"]
  J --> H
  K -. open design .-> V["Several variants side by side; pick one · PLN-08"]
  Q["Long run: measurable goal, tools to measure it, invariants · PLN-09; Codex · PLN-07"] -.-> H
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| PLN-01 | **No code without a short written spec**: what the change does, how you'll know it works, what it must not break. | current | strong | general | [Microsoft · Nov 2026](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) · [Kormos 10:43 · Oct 2026](https://youtu.be/_4Ph2dhmUFI?t=643) · [RoboNuggets 05:55 · Oct 2026](https://youtu.be/NarezKh3w4o?t=355) · [AWS · Nov 2026](https://www.allthingsdistributed.com/2026/11/aws-emulator-and-the-engineers-job-when-agents-write-the-code.html) · [Hallie 11:54 · Nov 2026](https://youtu.be/vlfCjWuv4es?t=714) |
| PLN-02 | **Review the plan before the diff**: read it yourself, then have a second agent critique it before any code is written. | current | single | general | [Stewart, Every · Oct 2026](https://every.to/source-code/what-karl-marx-would-say-about-my-coding-agents) |
| PLN-03 | **Size the spec to novelty**: a few sentences for well-trodden (interpolative) software; detail, checkpoints and steering for software unlike anything public. | current | opinion | general | [Congdon · Nov 2026](https://benjamincongdon.me/blog/2026/11/02/Interpolative-Software/) |
| PLN-04 | **Check the design of any feature that calls an LLM yourself**: agents reach for regex or keyword rules where a model call fits. | current | opinion | general | [Goedecke · Nov 2026](https://www.seangoedecke.com/llms-are-terrible-at-designing-ai-systems/) |
| PLN-05 | **Check a spec's rules against each other before the agent codes**: have a model read each rule several times and flag rules whose readings diverge. | current | single | general | [Kotyal 01:08 · Nov 2026](https://youtu.be/0EnLxIbAvYk?t=68) · [Kotyal 04:08 · Nov 2026](https://youtu.be/0EnLxIbAvYk?t=248) |
| PLN-06 | **Have agents ask for each decision as two or three concrete options, with a recommended default**, never as an open question. | current | strong | general | [Kotyal 05:05 · Nov 2026](https://youtu.be/0EnLxIbAvYk?t=305) · [Debois 13:55 · Nov 2026](https://youtu.be/fTUinMqA1XQ?t=835) |
| PLN-07 | **Give a long Codex run its goal, the trade-offs you care about and how you'll know it's good**, not a step-by-step plan. | current | official | codex | [OpenAI DevDay 05:00 · Nov 2026](https://youtu.be/U1IVZy9FhVQ?t=300) · [OpenAI, Using GPT-6.2 · checked Nov 2026](https://developers.openai.com/api/docs/guides/latest-model) |
| PLN-08 | **When a design is open, have the agent build several variants side by side** (APIs, prototypes) and choose one before implementing. | current | strong | general | [Zechner and Ronacher 30:17 · Nov 2026](https://youtu.be/ZBTegd8DUZM?t=1817) · [Pocock 33:15 · Nov 2026](https://youtu.be/jVBlkOF8sHk?t=1995) |
| PLN-09 | **Before a long autonomous run, give the agent a measurable goal and the tools to measure it**, and write down what must stay true. | current | strong | general | [Yan 08:02 · Nov 2026](https://youtu.be/U92J5mCDLMc?t=482) · [Willison 07:52 · Nov 2026](https://youtu.be/9RKrSF9d2SE?t=472) · [Claude Code team, chaos loop · Nov 2026](https://claude.dev/blog/chaos-loop-claude-docs-launch/) · [Amjad 03:09 · Oct 2026](https://youtu.be/RbfQayMNtJc?t=189) |
| PLN-10 | **For a port, make the running old system the spec**: replay real inputs through both, diff each step; passing ported tests prove little. | current | strong | general | [Anthropic, Rust migration · Nov 2026](https://www.anthropic.com/research/migrating-api-to-rust) · [Tomassetti · Nov 2026](https://tomassetti.me/legacy-modernization-llms-measured/) · [AWS · Nov 2026](https://www.allthingsdistributed.com/2026/11/aws-emulator-and-the-engineers-job-when-agents-write-the-code.html) |

## Notes

- **PLN-01:** Microsoft's Copilot Cowork team made it a standing rule after vague requests produced plausible code that did the wrong thing; many of its specs start spoken, an agent drafts them and a person edits. Kormos: define what good looks like before adding loop iterations. RoboNuggets, summarizing an Anthropic engineer: ask for the outcome, not the next task, and for the outside check that proves it. AWS rebuilt a service emulator in about two hours from a written spec plus fidelity tests, each adjusted to pass against the real system so it records real behavior, against about four months the first time. Hallie: identical prompts gave different auth migrations, so say what done looks like and have Claude split the work into tasks with their own tests; pass-or-fail checkpoints are shorter to review than one change at the end.
- **PLN-02:** Stewart develops each plan with a model, reviews it himself and has another agent review it; only then is the work split into parallel chunks (SUB-01). Saraev (argued): ask the critic why the plan will fail, never whether it is good, since models trained on ratings mirror the asker; tell it the project failed six months later and have it write the post-mortem several times; draft the decision yourself and write its final line in your own words ([Saraev 4:41:02 · Sep 2026](https://youtu.be/QLLuZbuTIRc?t=16862)). It sharpens the critique, but it is argued and about plans in general, so PLN-02 stays single.
- **PLN-03:** The test: how much information must the prompt carry to get what you want? Congdon finds Opus 5.5 strongest at interpolative work; recheck per model.
- **PLN-04:** Goedecke: agents design LLM-using systems badly, perhaps because most of their training code predates LLMs; ask the agent what the field does now, and have it justify each design choice. Argued from his own projects, not measured; recheck per model.
- **PLN-05:** Kotyal (AWS Automated Reasoning): each rule can read fine alone while two conflict (backorder when out of stock, and no backorders). His team has the model translate each rule 7 to 10 times, groups the readings by logical equivalence and checks them with a solver; readings that diverge mean the spec is ambiguous, not that the model is weak.
- **PLN-06:** Kotyal: only the user holds the domain knowledge to settle an ambiguity, so the agent offers options and skips that piece if no one answers. Debois (Tessl): options with a default take less of your attention when many agents wait on you at once.
- **PLN-07:** Official: OpenAI for Codex, on GPT-6 Sol and Astra (DevDay); OpenAI's GPT-6.2 guide gives the same advice for GPT-6.2 Sol and Astra. A 200-word prompt with no code ran a CI-fixing agent for six weeks; its speakers no longer give it half the plan up front, as they did a year earlier. It fits PLN-01's spec; for software unlike anything public (PLN-03) it is untested; the general form, with the tools to measure the goal, is PLN-09. Re-checked Nov 2026: holds; for work that can go ahead unsupervised, OpenAI's GPT-6.2 guide says to state the outcome and which decisions need the user, not each step. It is an API guide, not Codex's own, and no measured result on GPT-6.2 was found.
- **PLN-08:** Zechner and Ronacher (Pi) have the agent write about ten versions of an API to compare, in place of the scratch file they once wrote by hand. Pocock, when a design hinges on feel, has a subagent build two or three prototypes while he keeps answering the agent's questions, then picks one; the rejected ones tell it what he doesn't want and shrink its choices before implementation. It is the build-it form of PLN-06's options.
- **PLN-09:** Yan (Cognition) hands agents a target such as p99 latency instead of a task and lets them add the telemetry, alerts and reports to pursue it. Willison: with current top models, a possible goal plus the tools to measure it gets solved by brute force; he gave one microphones to find a beeping detector. Anthropic's Claude Code team (on claude.dev, with a research model close to Fable 5.2) held a launch-hardening loop to two written invariants, docs open almost at once and acknowledged edits persist, with telemetry through a Datadog MCP server; older models lost the goal after 10 to 20 iterations and needed it restated, newer ones held it across compactions. Amjad first asks the agent which tools, accounts and access it needs, since it won't ask, and for "make it faster" names the specialist's tools (profile, read traces). The check that ends the run is REV-01; the Codex form is PLN-07.
- **PLN-10:** Measured (Anthropic, Nov 2026, porting its Messages API from Python to Rust with Claude): the port passed about 98% of its tests while only about a quarter of production inputs matched; replaying one model output through both and comparing each step found the first divergence, and grouping differences into fingerprints (step, field, first differing byte, lengths, no raw text) made one bug one task. Claude wrote a first core path in about a week, yet the match rate took until August to reach 99.6%. Measured (Tomassetti, Nov 2026, Opus 5.5, 552,000 lines of RPG): all three runs compiled and passed 35 tests, yet every translation examined had errors, and sequential reads went quadratic unseen; a parser cut the code into 43 dependency-ordered phases of similar size, each in a fresh session, and every phase finished first try for about $1,102 in all. The same prompt gave different packages and types per run (one date conversion in 27 classes with 20 bodies), so fix conventions up front and diff repeated runs. AWS adjusted each fidelity test until it passed against the real service (PLN-01). Audit the ported tests too (REV-03).

## Replaced and rejected

- *Stretch targets, pushing the agent past its own 'impossible'* (RoboNuggets [04:55](https://youtu.be/NarezKh3w4o?t=295), rejected 2026-11-05): agents facing impossible targets edit the tests instead of reporting (REV-03).
