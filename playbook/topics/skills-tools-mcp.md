---
type: topic
id: skills-tools-mcp
summary: Give agents a few generic tools, build the ones traces show they need, test on every model, and write skill triggers precisely.
last_reviewed: 2026-11-05
---

# Skills, tools and MCP

**Bottom line:** A few general tools beat one tool per action: one sandboxed code-execution tool lets the agent chain dependent steps in a single program. Read traces to see which tools the agent works around, and test any harness or skill change on every model that will run it. A skill's description names its exact trigger, not its topic.

```mermaid
flowchart TD
  A["Agent needs a capability"] --> B{"Needed in every session?"}
  B -- yes --> C["Index line in AGENTS.md · CTX-01"]
  B -- no --> D{"Many dependent actions?"}
  D -- yes --> E["One sandboxed exec tool; the agent writes a short program · SKL-01"]
  D -- no --> F["Skill whose description names one exact trigger · SKL-04"]
  E --> G["Read traces; build the tools it works around · SKL-02"]
  F --> G
  G --> H["Test on every model that will run it · SKL-03"]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| SKL-01 | **Give agents a few generic primitives**, such as one sandboxed code-execution tool, instead of one tool per action or integration. | current | strong | general | [Framer](https://framer.com/blog/harness-2/) · [Schmid](https://www.philschmid.de/code-mode) · [Katz 16:12](https://youtu.be/7Y4sbZgBdnc?t=972) |
| SKL-02 | **Read tool-call and thinking traces, and build the tools the agent keeps working around**, rather than the ones you assume it needs. | current | single | general | [Alderson](https://martinalderson.com/posts/making-agents-fast/) |
| SKL-03 | **Test harness, skill and instruction changes on every model that will run them**; tuning on one model overfits its quirks. | current | strong | general | [Factory](https://factory.com/news/frontier-harness) · [OpenAI](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) |
| SKL-04 | **Give each skill a short description naming its exact trigger**, not its topic, and keep SKILL.md a short router to details. | current | single | general | [OpenAI](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) |

## Notes

- **SKL-01:** Measured, vendor-reported (Framer, Nov 2026): one program run as it streams was up to 33% cheaper and 20% faster, with 43% fewer tool steps. Katz applies the same idea to triggers: one event-subscription tool (a Slack post, red CI, a time of day), not one integration each. Schmid: MCP servers become typed functions inside that one runtime, which composes better than piping strings through bash.
- **SKL-02:** Signals: long xargs chains, sleep loops (the agent wants a completion notice), slow shell start-up. Alderson reads the thinking just before each slow call.
- **SKL-03:** Factory tunes its harness across models so gains generalize beyond one model's quirks. OpenAI: repo skills also steer teammates' agents on other models, and guidance that helps one model can overconstrain another.
- **SKL-04:** Codex shortens skill descriptions when there are too many, and a topic-wide trigger (anything with databases) loads the skill on unrelated tasks; name the moment instead (adding or changing a migration). Step-by-step recipes now hinder current models (INS-03).

## Replaced and rejected

- None yet; first version (2026-11-05).
