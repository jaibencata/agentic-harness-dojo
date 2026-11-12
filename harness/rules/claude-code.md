# Claude Code specifics

- Subagents use only Opus 5.5 and Sonnet 5.5, never Fable or Haiku. Always pass the model explicitly, because built-in agent types may default to another model.
- Prefer the tier agents, since effort can only be set in an agent definition:
  - `opus-max` (Opus 5.5, max effort): design, plan and security review, judgment calls;
  - `opus-high` (Opus 5.5, high effort): well-specified tasks;
  - `sonnet` (Sonnet 5.5): bounded work such as copies, sweeps, and data collection with a recipe.
- A lower-tier agent that meets a judgment call stops and reports instead of deciding.
- Start sessions at the repo root. `settings.json` loads only from the folder a session starts in.
