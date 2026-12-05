# Overview

How top practitioners work with coding agents, on one page. Agents: read [INDEX.md](INDEX.md), then open only the page you need.

```mermaid
flowchart TB
  subgraph workloop["The working loop"]
    direction LR
    INS["Instructions:<br/>short, enforced in code"] --> PLN["Plan:<br/>a spec per change"]
    PLN --> SUB["Build: parallel agents,<br/>one task each"]
    SUB --> REV["Review and test:<br/>outside checks decide"]
    REV --> TEAM["Ship within<br/>review capacity"]
    TEAM -->|what broke becomes<br/>a rule or a check| INS
  end
  subgraph across["Across every step"]
    direction LR
    CTX["Context and memory"] ~~~ SKL["Skills, tools, MCP"] ~~~ MOD["Models and cost"] ~~~ AUT["Autonomy and safety"]
  end
  across -.-> workloop
```

## Pages

| Page | Answers |
| --- | --- |
| [instructions](topics/instructions.md) | What goes in AGENTS.md or CLAUDE.md, and what to enforce in code instead |
| [planning-and-specs](topics/planning-and-specs.md) | What a spec holds and how much detail it needs |
| [subagents-and-parallel](topics/subagents-and-parallel.md) | How to split work across agents |
| [review-and-testing](topics/review-and-testing.md) | How to know agent work is right |
| [team-and-sdlc](topics/team-and-sdlc.md) | How a team absorbs agent output, from review to deploy |
| [context-and-memory](topics/context-and-memory.md) | What to load up front, what just in time, what to remember |
| [skills-tools-mcp](topics/skills-tools-mcp.md) | Which tools and skills to give agents, and how to write them |
| [models-and-cost](topics/models-and-cost.md) | Which model and effort per step, at what cost |
| [autonomy-and-safety](topics/autonomy-and-safety.md) | What to automate, and what an agent may reach |

## Seven practices with the most impact

1. [INS-01](topics/instructions.md): write only what the agent can't discover; cut repo overviews and /init output. Measured.
2. [INS-02](topics/instructions.md): enforce must-hold rules in hooks, CI or permissions; a prose rule is followed most of the time, not always. Measured; whether shorter files help is contested.
3. [CTX-01](topics/context-and-memory.md): put must-know knowledge in an always-loaded index, not in a skill that may never fire. Measured.
4. [PLN-01](topics/planning-and-specs.md): write a short spec before any code: what changes, how you'll check that it works, and what has to keep working.
5. [REV-03](topics/review-and-testing.md): weakening a test needs a human, and every new test must fail when its change is reverted. Measured.
6. [REV-02](topics/review-and-testing.md): review in a fresh context that sees only the ticket, the diff and the standards. Measured.
7. [TEAM-01](topics/team-and-sdlc.md): size agent output to review capacity; people review the high-risk changes.

## Reading the tables

- **Strength:** official means the maker of a model or agent says it about its own product, in its own docs or posts; strong means two independent sources or one measured result; single means one source; opinion means argued, not shown. Vendor-reported marks numbers a company published about its own work.
- **Status:** current means follow it; contested means sources of equal weight disagree, or a measured result disagrees with the maker.
- **Scope:** general, or the one agent a practice applies to; agent-specific mechanics sit in the notes.
