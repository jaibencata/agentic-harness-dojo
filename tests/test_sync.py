"""Tests for sync.sh, run in fake HOME folders.

Run from the repo root: python3 -m unittest discover -s tests
Upstream v1 is a git copy of this repo; a test that needs v2 changes that copy and commits again.
Every test runs once under each POSIX shell found here: sh, and dash where it exists.
"""
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHELLS = sorted({os.path.realpath(s) for s in ("/bin/sh", "/bin/dash") if os.path.exists(s)})
LEFTOVER = re.compile(r"\.(mine|dropped|sync)-")


def setUpModule():
    if not (REPO / "playbook").is_dir() or not (REPO / "sync.sh").is_file():
        raise RuntimeError("run these tests from a full copy of the repo")


def run_git(cwd, *args, env=None):
    """git with a throwaway identity and no global or system config, so a developer's setup can't leak in."""
    env = {"PATH": os.environ["PATH"], "HOME": str(cwd), "GIT_CONFIG_NOSYSTEM": "1", **(env or {})}
    cmd = ["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *args]
    return subprocess.run(cmd, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


def diff_lines(out):
    """The added and removed lines of the diffs in sync's output, without their indentation."""
    lines = []
    for line in out.splitlines():
        match = re.match(r"\s+([-+])(?![-+]{2} )\s*(.*)$", line)
        if match:
            lines.append(match.group(1) + match.group(2))
    return lines


def snapshot(root):
    """{relative path: (bytes, executable)} for every file under root."""
    files = {}
    for p in sorted(Path(root).rglob("*")):
        if p.is_file() and not p.is_symlink():
            files[p.relative_to(root).as_posix()] = (p.read_bytes(), bool(p.stat().st_mode & stat.S_IXUSR))
    return files


class SyncCases:
    shell = ""  # set by the per-shell classes at the bottom

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.up = self.tmp / "upstream"
        self.home = self.tmp / "home"
        self.claude = self.home / ".claude"
        self.home.mkdir()
        self.up.mkdir()
        junk = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
        for part in ("harness", "playbook", "skills"):
            shutil.copytree(REPO / part, self.up / part, ignore=junk)
        shutil.copy2(REPO / "sync.sh", self.up / "sync.sh")
        run_git(self.up, "init", "-q")
        self.commit("v1")

    def commit(self, message):
        run_git(self.up, "add", "-A")
        run_git(self.up, "commit", "-q", "-m", message)

    def sync(self, *args, expect=0, **env):
        """sync.sh's output; what it wrote to stderr is in self.err."""
        # The ceiling keeps git from finding a repo above the temp folder.
        environ = {"PATH": os.environ["PATH"], "HOME": str(self.home), "GIT_CEILING_DIRECTORIES": str(self.tmp), **env}
        run = subprocess.run([self.shell, str(self.up / "sync.sh"), *args], env=environ, capture_output=True, text=True)
        self.assertEqual(run.returncode, expect, run.stdout + run.stderr)
        self.err = run.stderr
        return run.stdout

    def allow_ls(self):
        """A change to this repo's settings.json: one more allow rule."""
        settings = self.up / "harness/settings.json"
        settings.write_text(settings.read_text().replace('"allow": [', '"allow": [\n      "Bash(ls)",', 1))

    def public(self):
        """{installed path: upstream file} for every file this repo owns, by the README's table."""
        harness = self.up / "harness"
        files = {"AGENTS.md": harness / "AGENTS.md"}
        for folder in ("rules", "agents", ".githooks"):
            files.update({p.relative_to(harness).as_posix(): p for p in (harness / folder).rglob("*") if p.is_file()})
        playbook = self.up / "playbook"
        files.update({"knowledge/" + p.relative_to(playbook).as_posix(): p for p in playbook.rglob("*") if p.is_file()})
        files.update({p.relative_to(self.up).as_posix(): p for p in (self.up / "skills").rglob("*") if p.is_file()})
        return files

    def write(self, path, data):
        target = self.claude / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def leftovers(self):
        return sorted(p.relative_to(self.claude).as_posix() for p in self.claude.rglob("*") if LEFTOVER.search(p.name))

    def test_first_install_into_an_empty_home(self):
        out = self.sync()
        installed = snapshot(self.claude)
        for path, source in self.public().items():
            self.assertEqual(installed[path][0], source.read_bytes(), path)
        self.assertTrue(installed[".githooks/pre-commit"][1], "the guard must stay executable")
        self.assertEqual(installed["CLAUDE.md"][0], b"@AGENTS.md\n")
        for name in ("settings.json", ".gitignore"):
            self.assertEqual(installed[name][0], (self.up / "harness" / name).read_bytes(), name)
        expected = set(self.public()) | {"CLAUDE.md", "settings.json", ".gitignore"}
        self.assertEqual({p for p in installed if not p.startswith(".dojo/")}, expected,
                         "nothing else is installed: no README, no sync.sh")
        owned = [line.split("\t")[0] for line in (self.claude / ".dojo/owned").read_text().splitlines()]
        self.assertEqual(sorted(owned), sorted(self.public()))
        head = run_git(self.up, "rev-parse", "--short", "HEAD").strip()
        self.assertTrue((self.claude / ".dojo/version").read_text().startswith(head))
        self.assertIn("isn't a git repo yet", out)

    def test_the_first_sync_overwrites_nothing(self):
        mine = {
            "CLAUDE.md": b"my own rules\n",
            "settings.json": b'{"model": "mine"}\n',
            "rules/mine.md": b"mine\n",
            "skills/my-skill/SKILL.md": b"mine\n",
            "AGENTS.md": b"an older AGENTS.md\n",
        }
        for path, data in mine.items():
            self.write(path, data)
        out = self.sync()
        for path, data in mine.items():
            self.assertEqual((self.claude / path).read_bytes(), data, path)
        self.assertIn("    AGENTS.md\n", out)
        self.assertIn("add the line @AGENTS.md", out)
        self.assertIn("settings.json: yours is kept", out)
        # From the next sync on, the AGENTS.md that was there counts as edited.
        out = self.sync()
        self.assertEqual((self.claude / "AGENTS.md").read_bytes(), self.public()["AGENTS.md"].read_bytes())
        copies = list(self.claude.glob("AGENTS.md.mine-*"))
        self.assertEqual([c.read_bytes() for c in copies], [mine["AGENTS.md"]])
        self.assertEqual((self.claude / "settings.json").read_bytes(), mine["settings.json"])

    def test_an_update_replaces_public_files_and_leaves_yours(self):
        self.sync()
        mine = {
            "CLAUDE.md": b"@AGENTS.md\nmy own line\n",
            "rules/mine.md": b"mine\n",
            "agents/mine.md": b"mine\n",
            "skills/my-skill/SKILL.md": b"mine\n",
        }
        for path, data in mine.items():
            self.write(path, data)
        names = self.home / ".agent-harness.names"
        names.write_text("Example Customer\n")
        topic = sorted((self.up / "playbook/topics").glob("*.md"))[0]
        agent = sorted((self.up / "harness/agents").glob("*.md"))[0]
        for changed in (topic, agent):
            changed.write_text(changed.read_text() + "\nA new line.\n")
        (self.up / "skills/fresh-review/new-reference.md").write_text("new\n")
        self.commit("v2")
        out = self.sync()
        for path, source in self.public().items():
            self.assertEqual((self.claude / path).read_bytes(), source.read_bytes(), path)
        for path, data in mine.items():
            self.assertEqual((self.claude / path).read_bytes(), data, path)
        self.assertEqual(names.read_text(), "Example Customer\n")
        self.assertEqual(self.leftovers(), [])
        self.assertIn("updated  knowledge/topics/" + topic.name, out)
        self.assertIn("updated  agents/" + agent.name, out)
        self.assertIn("added    skills/fresh-review/new-reference.md", out)

    def test_your_edit_is_kept_beside_the_new_version(self):
        self.sync()
        edited = {}
        for path in ("AGENTS.md", "skills/fresh-review/SKILL.md"):
            self.write(path, (self.claude / path).read_bytes() + b"\nmy edit\n")
            edited[path] = (self.claude / path).read_bytes()
        upstream = self.up / "harness/AGENTS.md"
        upstream.write_text(upstream.read_text() + "\nupstream edit\n")
        self.commit("v2")
        out = self.sync()
        for path, data in edited.items():
            self.assertEqual((self.claude / path).read_bytes(), self.public()[path].read_bytes(), path)
            copies = list((self.claude / path).parent.glob(Path(path).name + ".mine-*"))
            self.assertEqual([c.read_bytes() for c in copies], [data], path)
            self.assertFalse(copies[0].name.endswith(".md"), "Claude Code must never load the kept copy")
            self.assertIn(copies[0].relative_to(self.claude).as_posix(), out)

    def test_a_dropped_file_is_moved_aside_never_deleted(self):
        self.sync()
        topic = sorted((self.up / "playbook/topics").glob("*.md"))[-1]
        skill = sorted(p for p in (self.up / "skills").iterdir() if p.is_dir())[-1]
        dropped = {"knowledge/topics/" + topic.name: topic.read_bytes()}
        dropped.update({p.relative_to(self.up).as_posix(): p.read_bytes() for p in skill.rglob("*") if p.is_file()})
        topic.unlink()
        shutil.rmtree(skill)
        self.commit("v2")
        out = self.sync()
        owned = (self.claude / ".dojo/owned").read_text()
        for path, data in dropped.items():
            self.assertFalse((self.claude / path).exists(), path)
            aside = list((self.claude / path).parent.glob(Path(path).name + ".dropped-*"))
            self.assertEqual([a.read_bytes() for a in aside], [data], path)
            self.assertIn(aside[0].relative_to(self.claude).as_posix(), out)
            self.assertNotIn(path + "\t", owned)
        before = snapshot(self.claude)
        self.sync()
        self.assertEqual(snapshot(self.claude), before, "a second sync moves nothing more")

    def test_a_mode_change_here_reaches_your_copy(self):
        self.sync()
        (self.up / "skills/fresh-review/SKILL.md").chmod(0o755)
        self.commit("v2: executable")
        self.assertIn("updated  skills/fresh-review/SKILL.md", self.sync())
        self.assertTrue(os.access(self.claude / "skills/fresh-review/SKILL.md", os.X_OK))

    def test_a_link_in_place_of_your_file_is_yours_even_when_broken(self):
        self.claude.mkdir()
        targets = {name: self.tmp / "dotfiles-not-cloned-yet" / name for name in ("CLAUDE.md", "settings.json")}
        for name, target in targets.items():
            (self.claude / name).symlink_to(target)
        out = self.sync()
        for name, target in targets.items():
            self.assertTrue((self.claude / name).is_symlink(), f"{name} must stay your link")
            self.assertEqual(os.readlink(self.claude / name), str(target))
        self.assertIn("settings.json: yours is kept", out)
        self.assertIn("CLAUDE.md: add the line @AGENTS.md", out)

    def test_a_settings_change_shows_only_what_changed_upstream(self):
        self.sync()
        settings = self.claude / "settings.json"
        settings.write_text(settings.read_text().replace("{", '{\n  "model": "my-model",', 1))
        mine = {name: (self.claude / name).read_bytes() for name in ("settings.json", ".gitignore")}
        upstream = self.up / "harness/settings.json"
        text = upstream.read_text()
        self.assertEqual(text.count('"allow": [\n'), 1)
        upstream.write_text(text.replace('"allow": [\n', '"allow": [\n      "Bash(git rev-parse *)",\n'))
        ignore = self.up / "harness/.gitignore"
        ignore.write_text(ignore.read_text() + "/extra/\n")
        self.commit("v2")
        out = self.sync()
        for name, data in mine.items():
            self.assertEqual((self.claude / name).read_bytes(), data, name + " is yours")
        self.assertEqual(diff_lines(out), ['+"Bash(git rev-parse *)",', "+/extra/"])
        self.assertNotIn("my-model", out)
        out = self.sync()
        self.assertNotIn("changed here", out)

    def test_the_guard_check(self):
        self.assertIn("isn't a git repo yet", self.sync())
        run_git(self.claude, "init", "-q")
        out = self.sync(expect=1)
        self.assertIn("guard: off", out)
        self.assertIn("core.hooksPath .githooks", out)
        self.assertIn("names list is missing", out)
        run_git(self.claude, "config", "core.hooksPath", ".githooks")
        (self.home / ".agent-harness.names").touch()
        self.assertIn("guard: on", self.sync())
        # Everything sync installed, its record in .dojo/ included, commits with the guard on.
        run_git(self.claude, "add", "-A", env={"HOME": str(self.home)})
        run_git(self.claude, "commit", "-q", "-m", "harness", env={"HOME": str(self.home)})
        committed = run_git(self.claude, "ls-files").split()
        for path in (".dojo/owned", ".dojo/version", "AGENTS.md", "CLAUDE.md", "knowledge/INDEX.md"):
            self.assertIn(path, committed)
        # Sync restores the exec bit of a file it owns...
        (self.claude / ".githooks/pre-commit").chmod(0o644)
        out = self.sync()
        self.assertIn("updated  .githooks/pre-commit", out)
        self.assertIn("guard: on", out)
        # ...so the hook can't run only when this repo's copy lost the bit (a checkout without file modes).
        (self.up / "harness/.githooks/pre-commit").chmod(0o644)
        self.commit("v2: the hook lost its exec bit")
        self.assertIn("chmod +x", self.sync(expect=1))

    def test_the_guard_check_with_a_separate_git_dir(self):
        self.sync()
        (self.home / ".agent-harness.names").touch()
        git_dir = self.tmp / "harness.git"
        run_git(self.tmp, "init", "-q", "--bare", str(git_dir))
        where = {"GIT_DIR": str(git_dir), "GIT_WORK_TREE": str(self.claude)}
        self.assertIn("guard: off", self.sync(expect=1, **where))
        run_git(self.tmp, "--git-dir", str(git_dir), "config", "core.hooksPath", ".githooks")
        out = self.sync(**where)
        self.assertIn("guard: on", out)
        head = run_git(self.up, "rev-parse", "--short", "HEAD").strip()
        self.assertIn("sync: " + head, out, "the version comes from the clone, not from GIT_DIR")

    def test_a_second_sync_without_changes_changes_nothing(self):
        self.sync()
        before = snapshot(self.claude)
        out = self.sync()
        self.assertEqual(snapshot(self.claude), before)
        self.assertIn("installed 0, updated 0", out)

    def test_claude_config_dir_moves_the_target(self):
        elsewhere = self.tmp / "elsewhere"
        self.sync(CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertTrue((elsewhere / "AGENTS.md").is_file())
        self.assertFalse(self.claude.exists())

    def test_it_refuses_to_run_outside_a_git_clone(self):
        shutil.rmtree(self.up / ".git")
        self.sync(expect=1)
        self.assertFalse(self.claude.exists())

    def test_a_dry_run_changes_nothing_and_says_what_a_sync_would_do(self):
        out = self.sync("--dry-run")
        self.assertFalse(self.claude.exists(), "a dry run into an empty home creates nothing")
        self.assertIn("nothing was changed", out)
        self.sync()
        topic = sorted((self.up / "playbook/topics").glob("*.md"))[0]
        topic.write_text(topic.read_text() + "\nA new line.\n")
        (self.up / "skills/fresh-review/new-reference.md").write_text("new\n")
        skill = sorted(p for p in (self.up / "skills").iterdir() if p.is_dir())[-1]
        shutil.rmtree(skill)
        self.allow_ls()
        self.commit("v2")
        before = snapshot(self.claude)
        dry = self.sync("--dry-run")
        self.assertEqual(snapshot(self.claude), before, "a dry run changes nothing, .dojo/ included")
        self.assertIn("updated  knowledge/topics/" + topic.name, dry)
        self.assertIn("added    skills/fresh-review/new-reference.md", dry)
        self.assertIn("    skills/" + skill.name + "/SKILL.md.dropped-", dry)
        self.assertIn('+"Bash(ls)",', diff_lines(dry))
        # The sync then does what the dry run said.
        out = self.sync()
        changes = lambda text: [line for line in text.splitlines() if line.startswith(("    added", "    updated"))]
        self.assertEqual(changes(out), changes(dry))
        self.assertIn('+"Bash(ls)",', diff_lines(out))

    def test_a_pick_syncs_only_the_picked_paths(self):
        self.sync()
        topic = sorted((self.up / "playbook/topics").glob("*.md"))[0]
        old_topic = (self.claude / "knowledge/topics" / topic.name).read_bytes()
        topic.write_text(topic.read_text() + "\nA new line.\n")
        review = self.up / "skills/fresh-review/SKILL.md"
        review.write_text(review.read_text() + "\nA new line.\n")
        (self.up / "skills/new-skill").mkdir()
        (self.up / "skills/new-skill/SKILL.md").write_text("new\n")
        self.commit("v2")
        dry = self.sync("--dry-run", "skills/new-skill/")
        self.assertIn("added    skills/new-skill/SKILL.md", dry)
        self.assertNotIn("topics", dry)
        self.assertNotIn("fresh-review", dry)
        self.sync("./skills/new-skill/")
        self.assertEqual((self.claude / "skills/new-skill/SKILL.md").read_bytes(), b"new\n")
        self.assertEqual((self.claude / "knowledge/topics" / topic.name).read_bytes(), old_topic, "not picked")
        self.assertNotEqual((self.claude / "skills/fresh-review/SKILL.md").read_bytes(), review.read_bytes())
        self.assertIn("picked: skills/new-skill", (self.claude / ".dojo/version").read_text())
        # The record of the files not picked is kept, so the next full sync updates them as usual.
        out = self.sync()
        self.assertIn("updated  knowledge/topics/" + topic.name, out)
        self.assertIn("updated  skills/fresh-review/SKILL.md", out)
        self.assertEqual(self.leftovers(), [])

    def test_a_pick_moves_aside_only_the_dropped_files_inside_it(self):
        self.sync()
        topic = sorted((self.up / "playbook/topics").glob("*.md"))[-1]
        skill = sorted(p for p in (self.up / "skills").iterdir() if p.is_dir())[-1]
        topic.unlink()
        shutil.rmtree(skill)
        self.commit("v2")
        self.sync("playbook")
        self.assertFalse((self.claude / "knowledge/topics" / topic.name).exists())
        self.assertTrue((self.claude / "skills" / skill.name / "SKILL.md").exists(), "not picked, so not moved")
        self.assertIn("skills/" + skill.name + "/SKILL.md\t", (self.claude / ".dojo/owned").read_text())
        # A dropped skill can be picked by the path it had.
        self.sync("skills/" + skill.name)
        self.assertFalse((self.claude / "skills" / skill.name / "SKILL.md").exists())
        self.assertEqual(len(list((self.claude / "skills" / skill.name).glob("SKILL.md.dropped-*"))), 1)
        self.assertNotIn("skills/" + skill.name + "/", (self.claude / ".dojo/owned").read_text())

    def test_a_first_pick_installs_only_the_pick(self):
        self.sync("skills/fresh-review")
        installed = {p for p in snapshot(self.claude) if not p.startswith(".dojo/")}
        self.assertEqual(installed, {p for p in self.public() if p.startswith("skills/fresh-review/")},
                         "no CLAUDE.md, settings.json or other files unless picked")

    def test_shared_files_change_only_when_picked(self):
        self.sync()
        self.allow_ls()
        self.commit("v2")
        synced = (self.claude / ".dojo/settings.json.synced").read_bytes()
        out = self.sync("skills/fresh-review")
        self.assertNotIn("settings.json", out)
        self.assertEqual((self.claude / ".dojo/settings.json.synced").read_bytes(), synced)
        out = self.sync("harness/settings.json")
        self.assertIn('+"Bash(ls)",', diff_lines(out))

    def test_an_unknown_or_empty_pick_or_option_changes_nothing(self):
        self.sync()
        before = snapshot(self.claude)
        self.sync("skills/no-such-skill", expect=1)
        self.assertIn("installs nothing at skills/no-such-skill", self.err)
        for empty in ("", "/", "./"):
            self.sync(empty, expect=1)
            self.assertIn("an empty path picks nothing", self.err, repr(empty))
        self.sync("--force", expect=1)
        self.sync("skills/fresh-review", "--dry-run", expect=1)
        self.assertEqual(snapshot(self.claude), before)

    def test_claude_md_comes_with_agents_md_and_its_own_pick_only_explains(self):
        other = self.tmp / "other"
        out = self.sync("harness/CLAUDE.md", CLAUDE_CONFIG_DIR=str(other))
        self.assertFalse(other.exists(), "picked alone, it writes nothing, not even .dojo/")
        self.assertIn("sync harness/AGENTS.md to create it", out)
        self.sync("harness/AGENTS.md")
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), b"@AGENTS.md\n")
        self.assertFalse((self.claude / "settings.json").exists())
        self.write("CLAUDE.md", b"@AGENTS.md\nmine\n")
        before = snapshot(self.claude)
        out = self.sync("harness/CLAUDE.md")
        self.assertEqual(snapshot(self.claude), before, ".dojo/ included")
        compare = "diff " + str(self.claude / "CLAUDE.md")
        self.assertIn(compare, out)
        # Named with harness/AGENTS.md, it still gets its note...
        self.assertIn(compare, self.sync("harness/AGENTS.md", "harness/CLAUDE.md"))
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), b"@AGENTS.md\nmine\n")
        # ...and where CLAUDE.md is missing, harness/AGENTS.md creates it, so there's no "missing" note.
        third = self.tmp / "third"
        out = self.sync("harness/AGENTS.md", "harness/CLAUDE.md", CLAUDE_CONFIG_DIR=str(third))
        self.assertEqual((third / "CLAUDE.md").read_bytes(), b"@AGENTS.md\n")
        self.assertIn("created with the line @AGENTS.md", out)
        self.assertNotIn("CLAUDE.md: missing", out)
        self.assertNotIn("Compare it with", out, "the note looks at CLAUDE.md before this sync creates it")

    def test_a_skill_that_was_the_only_pick_can_still_be_dropped(self):
        self.sync("skills/fresh-review")
        files = {p for p in snapshot(self.claude) if p.startswith("skills/fresh-review/")}
        shutil.rmtree(self.up / "skills/fresh-review")
        self.commit("v2: fresh-review dropped")
        self.sync("skills/fresh-review")
        for path in files:
            self.assertFalse((self.claude / path).exists(), path)
        self.assertEqual(len([p for p in self.leftovers() if ".dropped-" in p]), len(files))
        self.assertNotIn("skills/fresh-review/", (self.claude / ".dojo/owned").read_text())

    def test_a_folder_pick_leaves_the_shared_files_alone(self):
        self.sync()
        self.allow_ls()
        self.commit("v2")
        synced = (self.claude / ".dojo/settings.json.synced").read_bytes()
        out = self.sync("harness")
        self.assertNotIn("settings.json", out)
        self.assertEqual((self.claude / ".dojo/settings.json.synced").read_bytes(), synced)
        (self.claude / ".gitignore").unlink()
        self.sync("harness")
        self.assertFalse((self.claude / ".gitignore").exists(), "shared files go only by their exact names")

    def test_a_pick_without_the_hook_says_how_to_install_it(self):
        self.claude.mkdir()
        run_git(self.claude, "init", "-q")
        run_git(self.claude, "config", "core.hooksPath", ".githooks")
        (self.home / ".agent-harness.names").touch()
        out = self.sync("skills/fresh-review", expect=1)
        self.assertIn("the hook isn't installed", out)
        self.assertIn("sync.sh harness/.githooks", out)
        self.assertNotIn("chmod +x", out)


# One test class per shell, so a failure names the shell it happened under.
for _shell in SHELLS:
    _name = "SyncUnder" + Path(_shell).name.capitalize()
    globals()[_name] = type(_name, (SyncCases, unittest.TestCase), {"shell": _shell})
