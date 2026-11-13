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

    def sync(self, expect=0, **env):
        # The ceiling keeps git from finding a repo above the temp folder.
        environ = {"PATH": os.environ["PATH"], "HOME": str(self.home), "GIT_CEILING_DIRECTORIES": str(self.tmp), **env}
        run = subprocess.run([self.shell, str(self.up / "sync.sh")], env=environ, capture_output=True, text=True)
        self.assertEqual(run.returncode, expect, run.stdout + run.stderr)
        return run.stdout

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


# One test class per shell, so a failure names the shell it happened under.
for _shell in SHELLS:
    _name = "SyncUnder" + Path(_shell).name.capitalize()
    globals()[_name] = type(_name, (SyncCases, unittest.TestCase), {"shell": _shell})
