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

`AGENTS.md` is a starting point. Installed with `sync.sh`, it belongs to this
repo: put your own lines in `CLAUDE.md`, under `@AGENTS.md`, and fork the repo
to change a rule itself. Installed by hand, it's yours to edit. Either way,
keep it free of tool-specific syntax so every agent reads it the same way;
Claude-only lines go in `CLAUDE.md`.

## Install

### Claude Code

`sync.sh` installs the harness, the playbook (as `~/.claude/knowledge`, where
`AGENTS.md` points agents) and the skills in `~/.claude`, then keeps them
current without touching your own files. From the folder you want the clone in:

```sh
git clone https://github.com/jaibencata/agentic-harness-dojo.git
agentic-harness-dojo/sync.sh
```

To update, pull and sync again:

```sh
git -C agentic-harness-dojo pull --ff-only
agentic-harness-dojo/sync.sh
```

[CHANGELOG.md](../CHANGELOG.md) lists each week's changed files under what sync
does with them, so you know which ones to merge by hand.

To see what a sync would change without changing anything, or to take only
part of an update, name the paths as the changelog lists them:

```sh
agentic-harness-dojo/sync.sh --dry-run
agentic-harness-dojo/sync.sh skills/motion-deck playbook
```

Files outside the paths you name stay as they are, and the next full sync
still updates them. The shared files go only by their exact names, such as
`harness/settings.json`.

Each file in `~/.claude` has one owner:

| Files | Owner | What sync does |
| --- | --- | --- |
| `AGENTS.md`, `rules/claude-code.md`, `.githooks/pre-commit`, this repo's agents and skills, the playbook in `knowledge/` | this repo | Replaces them with the new version on each sync |
| `CLAUDE.md`, your own rules, skills and agents, `~/.agent-harness.names` | you | Never touches them; creates `CLAUDE.md`, with the line `@AGENTS.md`, only if you have none |
| `settings.json`, `.gitignore` | shared | Installs them if missing; after that, shows only what changed here since your last sync, for you to merge by hand |

- **Your own rules go in `CLAUDE.md` or in your own files.** Each sync puts
  this repo's version of its files back in place. If you edited one, your copy
  is kept beside it as `<file>.mine-<time>`, and sync says so.
- **The first sync overwrites nothing.** It adds what's missing and lists what
  was already there. From the next sync on, those files count as edited.
- **Nothing is deleted.** A file this repo drops is moved aside as
  `<file>.dropped-<time>`. A file of this repo's that you delete comes back on
  the next sync.
- **What's installed is recorded in `~/.claude/.dojo/`:** the version, each
  file sync owns with its checksum, and `settings.json` and `.gitignore` as
  they were at your last sync. The `.gitignore` whitelist keeps that folder, so
  another machine knows what's installed.
- **Sync ends with the guard check** (see below), and exits 1 if `~/.claude` is
  a git repo without the guard.
- **`$CLAUDE_CONFIG_DIR`,** if set, replaces `~/.claude`.

### Codex

```sh
[ -e ~/.codex/AGENTS.md ] && echo "already there: ~/.codex/AGENTS.md"
mkdir -p ~/.codex/knowledge
cp -n harness/AGENTS.md ~/.codex/AGENTS.md
cp -Rn playbook/. ~/.codex/knowledge/
```

`cp -n` keeps a file you already have and exits with status 1 when it does, so
run these lines one by one, not chained with `&&`. Then point the `INDEX.md`
line in `AGENTS.md` at `~/.codex/knowledge/INDEX.md`. To update the playbook,
pull this repo and run `cp -R playbook/. ~/.codex/knowledge/`.

### Any other agent

Paste `AGENTS.md` into the tool's global or user instructions, and put
`playbook/` somewhere the agent can read. Agents that support skills can load
the folders in `skills/` from their own skills folder.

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

If `~/.claude` is versioned from a separate git directory (a bare repo), set
`GIT_DIR` to it and `GIT_WORK_TREE` to `~/.claude` when you run `sync.sh`, so
its guard check finds the repo.
