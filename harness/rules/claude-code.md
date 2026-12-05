# Claude Code specifics

- Subagents use only Opus 5.5 and Sonnet 5.5, never Fable or Haiku. Always pass the model explicitly, because built-in agent types may default to another model.
- Prefer the tier agents, since effort can only be set in an agent definition:
  - `opus-max` (Opus 5.5, max effort): design, plan and security review, judgment calls;
  - `opus-high` (Opus 5.5, high effort): well-specified tasks;
  - `sonnet` (Sonnet 5.5): bounded work such as copies, sweeps, and data collection with a recipe.
- A lower-tier agent that meets a judgment call stops and reports instead of deciding.
- Start sessions at the repo root. `settings.json` loads only from the folder a session starts in.
- In replies, lead with the outcome unless a skill sets the order, and skip preamble and step-by-step narration.
- Write PRs, commit messages, review comments and reports in Simple Technical English: short sentences, one idea each, in the code's own names. The repo's own conventions win: its language, PR template and commit style, and a skill's format and order. Lead with the result; a PR or comment waiting on a decision names it first. Link to a file in the repo for detail, but keep caveats, assumptions and open questions in the text, and paste the commands and values the reader runs.
- When you cut for length, keep every caveat, assumption and open question, every number and ID, and the evidence for what you verified.
