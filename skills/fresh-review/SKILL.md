---
name: fresh-review
description: Fresh-context review of the current branch's changes by a separate Claude process that sees only the ticket, the diff and the repo's review standards. Use before opening a PR, or when the user asks for a fresh review. Costs roughly 200-300k tokens per run.
allowed-tools: Bash(git merge-base *) Bash(git add -N *) Read
---

# Fresh-context review

A reviewer that never saw this session catches what the author can't. It gets only the goal, the diff and the standards, in a separate process, at max effort.

1. **Collect the inputs** into a scratch folder:
   - `goal.md`: the ticket text, or the goal and acceptance criteria in a few lines. Ask the user if there's no ticket.
   - `diff.patch`: `git diff $(git merge-base <base> HEAD)`: everything since the branch left the base, committed or not, without the base's later changes. Run `git add -N <new files>` first so new files show up. The base is the branch the PR will target, usually `main` or `master`.
   - `standards.md`: the repo's `REVIEW.md` or review section as it is on the base branch (`git show <base>:REVIEW.md`), so the branch can't rewrite its own standards. Otherwise leave it empty.
2. **Run the reviewer** from the repo root, so it can read surrounding code. `--add-dir` lets it open the scratch folder, which it can't read otherwise:
   ```bash
   claude -p "You are a fresh reviewer. Read <scratch>/goal.md, <scratch>/diff.patch and <scratch>/standards.md, then read only the code you need. Report at most 15 findings, most severe first. Each one gives file:line, the failing scenario (concrete input or state → wrong result), and a suggested fix. No style notes; nothing outside the diff unless the diff breaks it. Say 'no findings' if there are none." \
     --add-dir <scratch> --model claude-opus-5-5 --effort max --tools "Read,Grep,Glob" --settings '{"disableAllHooks":true}' --strict-mcp-config < /dev/null
   ```
   - `--tools` leaves the reviewer only read-only tools, so whatever the diff says, it can't run a command, edit a file or reach the network.
   - Hooks are off so none of them adds context to a reviewer that should start fresh; permission rules still apply.
   - The launch isn't pre-approved: the user sees the command and approves each run, which costs 200-300k tokens.
3. **Treat each finding as a claim to check, not a patch.** Confirm it in the code, then fix the whole class of problem.
4. **Review the fix diff once more** the same way. If three rounds keep finding problems in the same mechanism, stop patching and redesign it.
5. **Report:** the findings, which ones you confirmed and fixed, which you rejected (with the reason), and the evidence for each fix. If the diff touches instruction files (`CLAUDE.md`, `AGENTS.md`, `.claude/`, skills, `REVIEW.md`), say so first: the reviewer ran under the branch's versions of those files, so a person must read them.
