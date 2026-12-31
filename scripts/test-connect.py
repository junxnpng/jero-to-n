#!/usr/bin/env python3
"""Tests of connect.py, in a made-up home folder.

usage: python3 scripts/test-connect.py
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "connect.py"
REPO = SCRIPT.parent.parent
SKILLS = sorted(p.parent.name for p in (REPO / "skills").glob("*/SKILL.md"))


def tree(folder):
    """Everything in a folder: links with where they lead, files with their text."""
    out = {}
    for p in sorted(folder.rglob("*")):
        name = str(p.relative_to(folder))
        out[name] = "-> " + os.readlink(p) if p.is_symlink() else p.read_text() if p.is_file() else "folder"
    return out


class Connect(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "home"
        self.tool = self.home / ".tool"
        self.tool.mkdir(parents=True)
        self.backups = self.root / "backups"
        self.file = self.tool / "INSTRUCTIONS.md"
        self.skills = self.tool / "skills"

    def run_it(self, want, *args):
        run = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60,
                             env={"PATH": os.environ["PATH"], "HOME": str(self.home), "PYTHONDONTWRITEBYTECODE": "1",
                                  "CONNECT_BACKUPS": str(self.backups)})
        self.assertEqual(run.returncode, want, run.stdout + run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        return run.stdout + run.stderr

    def link(self, want=0, *more):
        return self.run_it(want, "link", "--instructions", self.file, "--skills", self.skills, *more)

    def backup(self):
        return max(self.backups.iterdir())

    def test_link_then_check_then_undo(self):
        before = tree(self.home)
        self.run_it(1, "check", "--instructions", self.file, "--skills", self.skills)
        self.link()
        self.assertEqual(os.readlink(self.file), str(REPO / "AGENTS.md"))
        self.assertEqual(sorted(os.listdir(self.skills)), SKILLS)
        self.assertTrue(all((self.skills / name / "SKILL.md").is_file() for name in SKILLS))
        self.run_it(0, "check", "--instructions", self.file, "--skills", self.skills)
        self.assertNotIn("backup:", self.link())
        self.assertEqual(self.backup().stat().st_mode & 0o777, 0o700)
        self.run_it(0, "undo", self.backup())
        self.assertEqual(tree(self.home), before)
        self.run_it(1, "undo", self.backup())

    def test_what_is_there_is_not_touched_without_replace(self):
        old = self.root / "old"
        (old / "tdd").mkdir(parents=True)
        (old / "tdd" / "SKILL.md").write_text("old")
        self.file.write_text("mine")
        self.skills.mkdir()
        (self.skills / "tdd").symlink_to(old / "tdd")
        (self.skills / "correct").mkdir()
        (self.skills / "correct" / "SKILL.md").write_text("a real folder")
        (self.skills / "my-own").mkdir()
        before = tree(self.root)
        out = self.link(1)
        for name in (self.file, self.skills / "tdd", self.skills / "correct"):
            self.assertIn(f"there   {name}", out)
        self.assertEqual(tree(self.root), before)
        self.link(0, "--replace")
        self.assertTrue((self.skills / "my-own").is_dir())
        self.assertEqual(os.readlink(self.skills / "tdd"), str(REPO / "skills" / "tdd"))
        self.assertEqual((old / "tdd" / "SKILL.md").read_text(), "old")
        self.run_it(0, "undo", self.backup())
        after = {k: v for k, v in tree(self.root).items() if not k.startswith("backups")}
        self.assertEqual(after, before)

    def test_dry_run_changes_nothing(self):
        self.file.write_text("mine")
        settings = self.tool / "settings.json"
        settings.write_text("{}")
        before = tree(self.root)
        self.assertIn("link", self.link(0, "--replace", "--dry-run"))
        self.run_it(0, "settings", settings, "--dry-run")
        self.assertEqual(tree(self.root), before)
        self.link(0, "--replace")
        linked = tree(self.root)
        self.assertIn("restore", self.run_it(0, "undo", self.backup(), "--dry-run"))
        self.assertEqual(tree(self.root), linked)

    def test_a_folder_that_is_a_link_is_refused(self):
        old = self.root / "old"
        old.mkdir()
        self.skills.symlink_to(old)
        self.link(1, "--replace")
        self.assertEqual(os.listdir(old), [])
        self.assertFalse(self.file.exists())

    def test_a_refusal_comes_before_the_first_change(self):
        old = self.root / "old.json"
        old.write_text("old")
        for name in ("a.json", "b.json"):
            (self.tool / name).symlink_to(old)
        (self.tool / "b.json.new").write_text("in the way")
        (self.tool / "file").write_text("no folder")
        (self.tool / "cfg").symlink_to(self.root)
        (self.tool / "folder").mkdir()
        (self.tool / "folder" / "auth.json").write_text("made up")
        self.skills.mkdir()
        (self.skills / "tdd").mkdir()
        (self.skills / "tdd" / ".env").write_text("made up")
        (self.tool / "locked.json").write_text("made up")
        closed = self.tool / "closed"
        closed.mkdir(mode=0o500)
        before = tree(self.root)
        for more in ([], ["--dry-run"]):
            self.run_it(1, "settings", self.tool / "a.json", self.tool / "b.json", *more)
            (self.tool / "locked.json").chmod(0)
            self.run_it(1, "settings", self.tool / "a.json", self.tool / "locked.json", *more)
            (self.tool / "locked.json").chmod(0o600)
            for wrong in (self.tool / "file" / "sub" / "skills", self.tool / "cfg" / "sub", closed / "skills", self.skills):
                self.run_it(1, "link", "--instructions", self.file, "--skills", wrong, "--replace", *more)
            self.run_it(1, "link", "--instructions", self.tool / "folder", "--replace", *more)
        self.assertEqual(tree(self.root), before)

    def test_names_with_spaces(self):
        folder = self.home / "my tool"
        folder.mkdir()
        self.backups = self.root / "my backups"
        out = self.run_it(0, "link", "--instructions", folder / "my file.md")
        self.assertIn(f"undo '{self.backup()}'", out)
        self.run_it(0, "undo", self.backup())
        self.assertEqual(os.listdir(folder), [])

    def test_settings_that_are_a_link_become_a_file(self):
        old = self.root / "old.json"
        old.write_text("old")
        linked, plain, new = (self.tool / n for n in ("linked.json", "plain.json", "new.json"))
        linked.symlink_to(old)
        plain.write_text("plain")
        before = tree(self.home)
        self.run_it(0, "settings", linked, plain, new)
        self.assertFalse(linked.is_symlink())
        self.assertEqual(linked.read_text(), "old")
        for p in (linked, plain, new):
            p.write_text("edited")
        self.assertEqual(old.read_text(), "old")
        self.run_it(0, "undo", self.backup())
        self.assertEqual(tree(self.home), before)
        self.assertEqual([p.read_text() for p in sorted((self.backup() / "undone").iterdir())], ["edited"] * 3)

    def test_secrets_and_wrong_places_are_refused(self):
        for name in ("auth.json", ".credentials.json", ".env", "x.env", "id_ed25519", "tokens.txt"):
            (self.tool / name).write_text("made up")
            self.assertNotIn("made up", self.run_it(1, "settings", self.tool / name))
        hidden = self.tool / "settings.json"
        hidden.symlink_to(self.tool / "auth.json")
        self.run_it(1, "settings", hidden)
        self.run_it(1, "settings", self.home)
        self.run_it(1, "link", "--instructions", "/")
        self.run_it(1, "link")
        self.assertFalse(self.backups.exists())

    def test_check_names_what_is_wrong(self):
        self.link()
        (self.skills / "tdd").unlink()
        (self.skills / "correct").unlink()
        (self.skills / "correct").symlink_to(self.root)
        (self.skills / "gone").symlink_to(REPO / "skills" / "gone")
        out = self.run_it(1, "check", "--skills", self.skills)
        for line in ("missing " + str(self.skills / "tdd"), "other   " + str(self.skills / "correct"),
                     "old     " + str(self.skills / "gone")):
            self.assertIn(line, out)

    def test_undo_after_a_run_that_broke_off(self):
        """The record names a change that was not made any more."""
        self.file.write_text("mine")
        self.run_it(0, "link", "--instructions", self.file, "--replace")
        with open(self.backup() / "record.jsonl", "a") as f:
            f.write('{"path": "%s", "was": "moved", "now": "x", "kept": "002-x"}\n' % (self.tool / "x"))
        (self.tool / "x").write_text("never moved")
        self.run_it(0, "undo", self.backup())
        self.assertEqual(self.file.read_text(), "mine")
        self.assertEqual((self.tool / "x").read_text(), "never moved")


if __name__ == "__main__":
    unittest.main()
