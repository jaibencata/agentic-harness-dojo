# harness

A working agreement for coding agents, ready to install. It puts the
playbook's practices into effect: plan before building, enforce must-hold
rules in code, review in a fresh context, and match each subagent's model to
the work. `AGENTS.md` works with any agent that reads it; Claude Code gets the
most, through the extras below.

| Path | What it is | Works with |
| --- | --- | --- |
| `AGENTS.md` | How to work with agents: working style, trust boundaries, engineering defaults | Any agent |
| `CLAUDE.md` | One line, `@AGENTS.md`, so Claude Code loads the shared file | Claude Code |
| `rules/claude-code.md` | Claude Code specifics, such as which model tier each subagent uses | Claude Code |
| `agents/` | `opus-max` (design and judgment), `opus-high` (well-specified tasks), `sonnet` (bounded work) | Claude Code |
| `settings.json` | Permission rules: what runs without asking, what always asks, what never runs | Claude Code |
| `.gitignore` | A whitelist: only these files are versioned; runtime data never is | Any (git) |
| `.githooks/pre-commit` | A guard that blocks secrets, absolute home paths, runtime files and listed names | Any (git) |

`AGENTS.md` is a starting point: keep what fits, change the rest. Keep it free
of tool-specific syntax so every agent reads it the same way; Claude-only
lines go in `CLAUDE.md`, under `@AGENTS.md`.

## Install

Nothing below replaces a file you already have: `cp -n` copies only what's
missing, and the first two lines list what's already there. Merge these by hand:

- `CLAUDE.md`: add the line `@AGENTS.md` to yours.
- `settings.json`: copy the permission rules you want into yours.
- `.gitignore`: merge the whitelist before your first commit, so runtime data
  such as credentials is never staged.

A file listed under `skills/` or `knowledge/` is an older copy; see
[Update](#update). `cp -n` exits with status 1 when it keeps a file, so don't
chain these lines with `&&` or run them under `set -e`.

### Claude Code

From a clone of this repo:

```sh
existing() { (cd "$1" && find . -type f) | while read -r f; do [ -e "$2/$f" ] && echo "already there: $2/${f#./}"; done; }
existing harness ~/.claude; existing skills ~/.claude/skills; existing playbook ~/.claude/knowledge
mkdir -p ~/.claude/skills ~/.claude/knowledge
cp -Rn harness/. ~/.claude/
cp -Rn skills/. ~/.claude/skills/
cp -Rn playbook/. ~/.claude/knowledge/
```

This installs the layer (including `.gitignore` and `.githooks`), every skill
(or copy only the ones you want) and the playbook, where `AGENTS.md` points
agents.

### Codex

```sh
[ -e ~/.codex/AGENTS.md ] && echo "already there: ~/.codex/AGENTS.md"
mkdir -p ~/.codex/knowledge
cp -n harness/AGENTS.md ~/.codex/AGENTS.md
cp -Rn playbook/. ~/.codex/knowledge/
```

Then point the `INDEX.md` line in `AGENTS.md` at `~/.codex/knowledge/INDEX.md`.

### Any other agent

Paste `AGENTS.md` into the tool's global or user instructions, and put
`playbook/` somewhere the agent can read. Agents that support skills can load
the folders in `skills/` from their own skills folder.

## Update

Pull this repo, then copy the playbook again without `-n`, into the folder you
installed it in (`~/.codex/knowledge` for Codex):

```sh
cp -R playbook/. ~/.claude/knowledge/
```

Do the same for a skill, `cp -R skills/<name> ~/.claude/skills/`, only if you
haven't changed your copy of it.

## Version it with the guard

```sh
cd ~/.claude && git init && git config core.hooksPath .githooks
touch ~/.agent-harness.names
[ "$(git -C ~/.claude config core.hooksPath)" = .githooks ] && [ -x ~/.claude/.githooks/pre-commit ] && echo "guard on"
```

The guard blocks any name listed in `~/.agent-harness.names`, one per line;
the file is never committed and the guard stops if it is missing. Put your
employer's and customers' names there. The `.gitignore` is a whitelist, so
runtime data such as credentials and history is never staged.
