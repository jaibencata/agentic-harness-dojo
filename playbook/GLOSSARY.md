# Glossary

Terms the topic pages use, one line each.

- **AGENTS.md:** the instruction file Codex and most agents read at session start; Claude Code reads it when no CLAUDE.md exists, or always with the right setting.
- **CLAUDE.md:** Claude Code's instruction file, loaded from the working folder and every folder above it.
- **`@path` import:** a CLAUDE.md line that pulls in another file, such as `@AGENTS.md`; Claude Code expands it, Codex doesn't.
- **/init:** the command that generates a starter instruction file by summarizing the repo.
- **Project instructions:** the Claude Code setting that picks which instruction files load: CLAUDE.md, AGENTS.md or both.
- **project_doc_max_bytes:** Codex's cap on the joined AGENTS.md text, 32 KiB by default.
- **Harness:** everything around the model that makes it an agent: instructions, tools, hooks, permissions and the loop.
- **Nudge:** wording meant to push a model harder (CRITICAL, MUST, run the tests) rather than to inform it.
- **Shim:** a small deterministic patch in the harness that corrects one known model misbehavior.
- **Hook:** a command the harness runs at a fixed moment, such as PreToolUse (before a tool call) or PostToolUse (after one).
- **Allow rule (trust-list):** a permission entry that lets a command or script run without asking each time.
- **Skill:** a folder with a SKILL.md and resources that the agent loads when the task matches the skill's description.
- **MCP:** Model Context Protocol, a standard way to plug outside tools and data into an agent.
- **Exec tool (code-execution tool):** one tool that runs a short program in a sandbox, in place of many single-action tools.
- **Event-subscription tool:** one tool through which an agent asks to be woken by events: a message, red CI, a time of day.
- **Trace:** the record of an agent's tool calls and, where visible, its thinking.
- **Docs index:** a compact list of pointers to documentation files, kept in the always-loaded instruction file.
- **Just-in-time loading:** loading a doc, tool or skill only at the step that needs it.
- **Context rot:** the drop in recall as the context window fills.
- **Long-term memory:** notes an agent keeps across sessions, such as Claude Code's auto memory.
- **Subagent:** an agent started by another agent, with its own fresh context.
- **Orchestrator:** the agent or script that starts other agents and collects their results.
- **Worktree:** an extra git working copy of the same repo, so parallel agents don't overwrite each other.
- **State machine:** code that fixes a workflow's steps, allowed transitions, retries and end condition.
- **Spec:** a short written description of a change: what it does, how you'll know it works, what it must not break.
- **Interpolative software:** software close to what models saw in training, so a few sentences can specify it.
- **Fresh context:** a session that hasn't seen the author's work and gets only the ticket, the diff and the standards.
- **In-memory fake:** a lightweight stand-in for a real service, used to keep tests fast and deterministic.
- **Reasoning effort:** how much a model thinks per request; higher settings cost more and run slower.
- **Cache hit:** reuse of an already-processed prompt prefix, which is cheaper and faster than new input.
- **Blast radius:** what an agent could damage if it misbehaves.
- **Egress:** outbound network traffic; an egress allowlist permits only known hosts.
- **Auto-review:** Codex's monitor that approves or blocks actions leaving the sandbox, in place of the user.
- **Instruction files:** AGENTS.md, CLAUDE.md, the .claude/ folder, skills and reviewer config.
- **Measured:** backed by a controlled comparison with numbers.
- **Vendor-reported:** numbers a company published about its own product or work.
