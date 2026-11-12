---
type: topic
id: team-and-sdlc
summary: Size agent output to review capacity, set rigor per system by what failure costs, and chain agents from bug report to deploy watch.
last_reviewed: 2026-11-05
---

# Team and SDLC

**Bottom line:** Agents move the bottleneck from writing code to reviewing and deciding, so measure the whole pipeline and spend human review where the risk is. Decide rigor per system by what failure and replacement would cost, not by one blanket rule. Agents can cover the lifecycle beyond coding: triage, fixes with proof, and watching deploys.

```mermaid
flowchart LR
  A["New system or change"] --> B{"High failure cost, replacement cost, dependencies or upkeep? · TEAM-02"}
  B -- yes --> C["Full rigor"]
  B -- no --> D["Disposable and sandboxed · AUT-03"]
  C --> E["Agents: triage, fix with video proof, watch the deploy · TEAM-03"]
  D --> E
  E --> F["People review high-risk changes and disagreements · TEAM-01"]
  F --> G["Instrument the pipeline; review capacity caps output · TEAM-01"]
  G -.-> A
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| TEAM-01 | **Size agent output to review capacity**: instrument the pipeline, and spend human review on high-risk changes and cases where checks or reviewers disagree. | current | strong | general | [Kormos 08:08](https://youtu.be/_4Ph2dhmUFI?t=488) · [Saarinen](https://karrisaarinen.com/posts/our-organizations-are-being-ddosed-from-the-inside/) · [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) |
| TEAM-02 | **Set rigor per system** by failure consequences, replacement cost, dependencies and maintenance cost; full rigor where they're high, and estimate high. | current | opinion | general | [Kanat-Alexander 08:50](https://youtu.be/bU5gDVyu_28?t=530) |
| TEAM-03 | **Chain agents across the lifecycle**: a bug report triggers triage, a cloud agent fixes it with before-and-after video, a watcher checks the deploy. | current | single | general | [Katz 11:09](https://youtu.be/7Y4sbZgBdnc?t=669) |

## Notes

- **TEAM-01:** Kormos: once agents speed up coding, review and security scans become the next bottleneck. Saarinen: changes now outrun the capacity to understand, review and decide, and working code doesn't show that a change should exist. Microsoft: automated checks and agent reviewers see every change; people take the high-risk ones, production impact and disagreements.
- **TEAM-02:** Contradicts blanket rules either way (quality always matters, or never does with agents). Standardizing languages and frameworks keeps rigor cheap, since agents and linters face fewer stacks ([12:53](https://youtu.be/bU5gDVyu_28?t=773)).
- **TEAM-03:** Triggers come from one event-subscription tool (SKL-01). Long-running agents belong in the cloud with saved state, so work survives a sleeping laptop (Katz 12:07).

## Replaced and rejected

- None yet; first version (2026-11-05).
