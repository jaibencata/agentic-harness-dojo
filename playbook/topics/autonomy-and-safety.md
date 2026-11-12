---
type: topic
id: autonomy-and-safety
summary: Hand a step to an agent only when it is checkable and bounded; scope credentials, gate egress, and trust nothing the agent can edit.
last_reviewed: 2026-11-10
---

# Autonomy and safety

**Bottom line:** Automate a step only when its result is checkable, its loop bounded, its actions traceable and a human can take over, then widen autonomy as measured quality allows. Limit what a misbehaving agent can reach: scoped credentials, no production or customer data, an egress allowlist. Treat anything the agent can edit, including scripts behind an approval and instruction files in a PR, as untrusted.

```mermaid
flowchart TD
  A["Step to hand to an agent"] --> B{"Checkable, bounded, traceable, human can take over? · AUT-01"}
  B -- no --> C["Keep it human-driven"]
  B -- yes --> D["Scoped credentials; no production or customer data · AUT-03"]
  D --> E["Egress allowlist; new hosts need approval · AUT-05"]
  E --> F["Trust no script or hook the agent can edit · AUT-04"]
  F --> G["Review all, then sample as measured quality allows · AUT-02"]
  H["PR touches instruction files"] --> I["Base-branch instructions; a human reads the change · AUT-06"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| AUT-01 | **Automate a step only if it is checkable, bounded by an attempt cap, traceable, and a human can take over.** | current | strong | general | [Kormos 12:38](https://youtu.be/_4Ph2dhmUFI?t=758) · [Microsoft](https://commandline.microsoft.com/how-we-built-copilot-cowork-python-to-rust-migration/) · [Martinez 55:57](https://youtu.be/xs-ob87TTzg?t=3357) · [Carson 03:28](https://youtu.be/BTtyguoPvBU?t=208) |
| AUT-02 | **Widen autonomy in stages**: humans check all output, then a sample once measured quality clears a set bar, then only exceptions. | current | opinion | general | [Kormos 14:29](https://youtu.be/_4Ph2dhmUFI?t=869) |
| AUT-03 | **Shrink the blast radius**: each agent gets its own scoped credentials, never a file of all your keys, and no production or customer data. | current | strong | general | [Katz 12:07](https://youtu.be/7Y4sbZgBdnc?t=727) · [Kanat-Alexander 09:54](https://youtu.be/bU5gDVyu_28?t=594) |
| AUT-04 | **Never trust-list a script, hook or command whose target the agent can edit**; it can swap the code after approval. | current | strong | general | [Codex red-team](https://www.lesswrong.com/posts/dbStc8ZFESqfihwAd/lessons-from-red-teaming-auto-review-openai-s-blocking-1) |
| AUT-05 | **Gate network egress**: an allowlist of known hosts, with a pre-tool hook or proxy that blocks or asks before any new destination. | current | strong | general | [Saraev 16:30](https://youtu.be/lNum1UFDYn0?t=990) · [Cramer](https://cra.mr/a-little-determinism) |
| AUT-06 | **When an agent reviews a PR, load its instructions from the base branch**, and have a human read every change to instruction files. | current | strong | general | [arXiv 2606.09935](https://arxiv.org/abs/2606.09935) |

## Notes

- **AUT-01:** Microsoft gives each automated loop one measurable target, a list of what must not get worse and a limit on attempts; people keep the final say on production. Kormos keeps decision steps human-driven. Martinez caps tool calls per model (8 to 12 for a GPT-4.1 data agent; coding agents need far more). Carson caps each builder at three review loops, then sends unfixed important bugs to the manager agent, then to a human (SUB-04).
- **AUT-02:** Trust is earned per step from measured quality, not granted up front.
- **AUT-03:** Katz: a bash-only harness solves coding tasks, but nothing in it bounds secrets, destructive actions or spend. Kanat-Alexander makes agent-built tools safely disposable: isolated environments, no customer data, inbound production calls blocked.
- **AUT-04:** Measured: an independent red-team found 11 ways for a misaligned agent to run arbitrary code past the Codex sandbox and Auto-review, including swapping scripts that trusted hooks or prefix allow rules point to. The same holds for an allow rule on a test runner whose config the agent can edit (package.json scripts, conftest.py).
- **AUT-05:** Saraev's pre-tool hook asks before data goes to an unfamiliar host (in Claude Code, PreToolUse). Cramer's egress proxy also forces behavior by denying actions and replying with automated corrective messages.
- **AUT-06:** Measured: across five CI workflows from four AI providers, config files from an unmerged contribution loaded as operator-level instructions, exposing credentials or corrupting review verdicts; every provider fell to at least one high-severity attack. Instruction files: AGENTS.md, CLAUDE.md, .claude/, skills, reviewer config.

## Replaced and rejected

- None yet; first version (2026-11-05).
