---
type: topic
id: context-and-memory
summary: Keep must-know knowledge in a small always-loaded index, load the rest just in time, and keep task state out of memory.
last_reviewed: 2026-11-05
---

# Context and memory

**Bottom line:** Every loaded token costs attention, so load a compact index of file pointers up front and let the agent open docs, tools and skills when a step needs them. Must-know knowledge goes in that index, not in a skill the agent may never call. Task state lives with the task; only durable preferences and proven workflows go into long-term memory.

```mermaid
flowchart LR
  A["Session starts"] --> B["Always loaded: short AGENTS.md with a docs index · CTX-01"]
  B --> C["A step needs detail"]
  C --> D["Agent opens that doc, tool or skill · CTX-01"]
  D --> E["To-dos and progress notes stay with the task · CTX-02"]
  E --> F{"Durable preference or proven workflow?"}
  F -- yes --> G["Promote to long-term memory"]
  F -- no --> H["Let it end with the task"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| CTX-01 | **Put must-know knowledge in an always-loaded compact index** of file pointers, not in a skill; load details, tools and skills just in time. | current | strong | general | [Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) · [Next.js evals](https://nextjs.org/evals) · [Anthropic](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) · [Martinez 37:24](https://youtu.be/xs-ob87TTzg?t=2244) |
| CTX-02 | **Keep task state out of long-term memory**: to-dos and progress notes live with the task; promote only durable preferences and proven workflows. | current | opinion | general | [Martinez 26:31](https://youtu.be/xs-ob87TTzg?t=1591) |

## Notes

- **CTX-01:** Measured, vendor-reported (Vercel, Jan 2026): an 8 KB docs index in AGENTS.md passed 100% of its Next.js 16 evals, while a skill went uninvoked in 56% of cases and scored the same as no docs (53%). Model-dependent: in the 2026-10-30 Next.js evals, AGENTS.md lifts Sonnet 5 from 82% to 100%, and Opus 5.5 and Fable 5.1 already pass 100% without it. Anthropic and Martinez: recall drops as the context fills (context rot).
- **CTX-02:** Saving everything bloats memory and every later context. For the task side, Anthropic's pattern is a to-do list or NOTES.md that the agent keeps outside the context window and re-reads.

## Replaced and rejected

- None yet; first version (2026-11-05).
