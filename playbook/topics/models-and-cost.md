---
type: topic
id: models-and-cost
summary: Measure cost and time per task next to pass rate; try lower reasoning effort and cheaper models per step before defaulting high.
last_reviewed: 2026-11-05
---

# Models and cost

**Bottom line:** Harnesses that tie on quality can differ widely in cost, so track cost and time per task beside pass rate. Lower reasoning effort often keeps most of the score for a fraction of the cost; measure it on your own task types and re-check at each model release.

```mermaid
flowchart LR
  A["Your task types"] --> B["Measure pass rate, cost and time per task · MOD-01"]
  B --> C{"Does the lowest effort keep the score? · MOD-02"}
  C -- yes --> D["Use the lower setting"]
  C -- no --> E["Keep the higher setting"]
  D --> F["Route each step to the cheapest model that passes; raise cache hits · MOD-01"]
  E --> F
  F -- each model release --> B
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| MOD-01 | **Track cost and time per task beside pass rate**, then tune cache hits, token use and which model runs each step. | current | strong | general | [Katz 13:21](https://youtu.be/7Y4sbZgBdnc?t=801) · [Jev demo 06:04](https://youtu.be/VE5dsWll06M?t=364) |
| MOD-02 | **Test low reasoning effort on your own task types before defaulting to high**; it often keeps most of the score for far less. | current | strong | general | [Vals AI](https://www.vals.ai/blogs/reasoning-effort) · [Alderson](https://martinalderson.com/posts/making-agents-fast/) |

## Notes

- **MOD-01:** Measured, vendor-reported (Katz): harnesses that scored the same on evals differed widely in cost per task, and tuning cut cost and latency with no quality loss. The Jev demo routes each task with a fast complexity classifier; it is a LangChain product demo, cited for the pattern only.
- **MOD-02:** Measured, vendor-reported (Vals AI, 2026-11-03): at their lowest setting, four of seven frontier models kept at least 80% of their score for half the cost or less; it varies by model and task. Alderson: a fast-tier model at maximum thinking runs far slower than a slow tier at low thinking, so check effort first when agents are slow.

## Replaced and rejected

- *Self-host an open-weight model to cut coding cost 10x* (Revolut, [The Register](https://www.theregister.com/ai-and-ml/2026/11/03/british-fintech-revolut-slashes-ai-coding-costs-10x-by-cutting-out-claude-and-going-self-hosted/5307345), rejected 2026-11-05): one press report of a company-wide switch, not a workflow most teams can act on.
