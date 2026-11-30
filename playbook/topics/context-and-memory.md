---
type: topic
id: context-and-memory
summary: Keep must-know knowledge in a small always-loaded index, load the rest just in time, and revise memory from past sessions.
last_reviewed: 2026-11-29
---

# Context and memory

**Bottom line:** Every loaded token costs attention, so load a compact index of file pointers up front and let the agent open docs, tools and skills when a step needs them. Must-know knowledge goes in that index, not in a skill the agent may never call. Task state lives with the task, and a long task restarts from a handoff file in a fresh session rather than compacting; only durable preferences and proven workflows go into long-term memory. Revise that memory on a schedule from past session logs instead of only appending to it, and give each fact shared between agents its source and as-of time.

```mermaid
flowchart LR
  A["Session starts"] --> B["Always loaded: short AGENTS.md with a docs index · CTX-01"]
  B --> C["A step needs detail"]
  C --> D["Agent opens that doc, tool or skill · CTX-01"]
  D --> E["To-dos and progress notes stay with the task · CTX-02"]
  E --> F{"Durable preference or proven workflow? · CTX-02"}
  F -- yes --> G["Promote to long-term memory"]
  F -- no --> H["Let it end with the task"]
  G --> I["Scheduled pass rereads past sessions; corrects and links notes · CTX-03"]
  I -.-> B
  E -.-> S["Shared facts carry source and as-of time · CTX-04"]
  E --> R["Long task, phase change: handoff file, fresh session, no compaction · CTX-05"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| CTX-01 | **Put must-know knowledge in an always-loaded compact index** of file pointers, not in a skill; load details, tools and skills just in time. | current | strong | general | [Vercel · Jan 2026](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) · [Next.js evals · checked Nov 2026](https://nextjs.org/evals) · [Anthropic, context engineering · Sep 2025](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) · [Martinez 37:24 · Jun 2026](https://youtu.be/xs-ob87TTzg?t=2244) · [Anthropic memory · Nov 2026](https://www.anthropic.com/research/components-of-agent-memory) · [Claude Code docs · checked Nov 2026](https://code.claude.com/docs/en/memory#auto-memory) · [Anthropic, always-on agents · Nov 2026](https://claude.com/resources/articles/building-always-on-agents) |
| CTX-02 | **Keep task state out of long-term memory**: to-dos and progress notes live with the task; promote only durable preferences and proven workflows. | current | strong | general | [Martinez 26:31 · Jun 2026](https://youtu.be/xs-ob87TTzg?t=1591) · [Anthropic memory · Nov 2026](https://www.anthropic.com/research/components-of-agent-memory) · [OpenAI DevDay 14:38 · Nov 2026](https://youtu.be/U1IVZy9FhVQ?t=878) · [Anthropic, always-on agents · Nov 2026](https://claude.com/resources/articles/building-always-on-agents) |
| CTX-03 | **Schedule a memory pass that rereads past session logs** and corrects, merges and links the agent's notes, rather than only appending to them. | current | strong | general | [Anthropic memory · Nov 2026](https://www.anthropic.com/research/components-of-agent-memory) · [Meta 12:48 · Nov 2026](https://youtu.be/_NBx2NNOuA4?t=768) · [Anthropic, Managed Agents 12:27 · Nov 2026](https://youtu.be/8Aoq6mJeAXI?t=747) |
| CTX-04 | **Tag each fact in shared context with its source and as-of time**, reject stale or unsourced ones, and never count agents reading it as independent. | current | single | general | [Konda 11:35 · Nov 2026](https://youtu.be/DxP5aW4VknQ?t=695) · [Konda 08:31 · Nov 2026](https://youtu.be/DxP5aW4VknQ?t=511) |
| CTX-05 | **On long tasks, restart in a fresh session from a handoff file** (goal, verified decisions, exact paths) instead of compacting one long session. | current | strong | general | [Paradigm 3 · Nov 2026](https://www.paradigm3.org/research/swarms) · [Schmid · Nov 2026](https://www.philschmid.de/gemini-4-neon-context-engineering) |

## Notes

- **CTX-01:** Measured, vendor-reported (Vercel, Jan 2026): an 8 KB docs index in AGENTS.md passed 100% of its Next.js 16 evals, while a skill went uninvoked in 56% of cases and scored the same as no docs (53%). Model-dependent: in the 2026-10-30 Next.js evals, AGENTS.md lifts Sonnet 5 from 82% to 100%, and Opus 5.5, Fable 5.1 and GPT 6.1 Terra already pass 100% without it. Anthropic and Martinez: recall drops as the context fills (context rot). Anthropic's memory post: keep the preloaded layer small and link down to details; Claude Code loads only the first 200 lines or 25 KB of its auto-memory MEMORY.md. Anthropic's always-on agents post loads an index, the standing instructions and a record of what the user was already told every run, reads notes and progress files on demand, and keeps pointers to trackers rather than copies. Buykin (Maersk), on a production agent: when the model chose what to load it loaded everything and acted on it, so there the runtime picks the few facts the model sees and the model passes handles to large data sets ([Buykin 21:00 · Nov 2026](https://youtu.be/oeknLUsN_GE?t=1260)). Re-checked Nov 2026: holds on Anthropic's memory post and the Claude Code memory docs; no measurement yet on Sonnet 5.5 or Fable 5.2.
- **CTX-02:** Saving everything bloats memory and every later context. For the task side, Anthropic's pattern is a to-do list or NOTES.md that the agent keeps outside the context window and re-reads. Anthropic's memory post: save what can't be re-derived, such as strategies and tested rules, not state the agent can see again. OpenAI, on long Codex runs: a line in AGENTS.md has the agent keep a work log of what is done and what is left, which it re-reads to resume. Anthropic's always-on agents post: compaction and a new session both lose detail, so write what must last to memory during the run. Buykin keeps memory in files of two kinds, what happened and what is true now, and starts each session from the second ([Buykin 32:07 · Nov 2026](https://youtu.be/oeknLUsN_GE?t=1927)).
- **CTX-03:** Measured, vendor-reported (Anthropic, Nov 2026, Opus 5), not on a coding task: over a 350,000-file docs corpus, a wiki built by this dreaming pass met 13% of graded criteria after 2 sessions and 48% after 128; wiki plus search reached 61%, against 53% for search alone. Tell the agent what memory is for, not a fixed procedure: a record-only-failures rule cut Opus 5's gain. Give parallel writers one page each: a shared table kept 41 of 57 contract facts, one page per contract all 57. Meta's on-call agent scores which shared-memory entries helped, promotes or retires them automatically, and reopens an entry when someone says it was wrong. Anthropic, on Claude Managed Agents: memory written only during tasks grows incoherent, and versioning each memory change with an audit trail made a scheduled consolidation pass easy to add later ([Anthropic, Managed Agents 15:11 · Nov 2026](https://youtu.be/8Aoq6mJeAXI?t=911)). Martin (Anthropic, on AI Engineer's stage): a wrongly noted landmark kept Claude looping in Pokémon until a dreaming pass fixed it ([Martin 13:46 · Nov 2026](https://youtu.be/wrfbI5eyLAI?t=826)). Re-checked Nov 2026: Anthropic's post (2026-11-06) names Opus 5 agents for the wiki run; on its CL-Bench task, Opus 5.5 (0.655 to 0.838) and Sonnet 5.5 (0.644 to 0.833) gained from memory about as much as Opus 5; it leaves the dreaming cadence open.
- **CTX-04:** Konda (Microsoft): one unmeasured guess written to shared context is read by other workers as fact, so three agreeing subagents can be one unsupported sentence; independent evidence needs independent sources (REV-02). Zechner and Ronacher (Pi) saw an agent trust a note that a table held 2,000 records, written when the database was empty, long after it held millions; date-stamp numbers in agent-kept notes or leave them out ([Zechner and Ronacher 31:24 · Nov 2026](https://youtu.be/ZBTegd8DUZM?t=1884)). It backs the as-of time, not the rest of the row, so CTX-04 stays single.
- **CTX-05:** Measured (Paradigm 3, Nov 2026, on GPT-6.1 Sol and Terra, one porting task): a single agent that restarted its session with only the files on disk beat every team (97.0% against 93.2% for Sol at 32M tokens); the authors blame stale compacted history. Schmid (on Gemini 4 Neon) writes the handoff at each phase change and, if he compacts at all, waits until about 500k tokens of a 1M window. Anthropic's always-on agents post: compaction and a new session both lose detail, so write what must last during the run (CTX-02). Amjad instead raises Claude Code's auto-compaction window (SUB-01). Not yet measured on Claude models.

## Replaced and rejected

- None yet; first version (2026-11-05).
