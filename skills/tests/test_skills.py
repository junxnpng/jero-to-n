"""Every skill folder has the same shape and points only to what is here."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(p.parent for p in ROOT.glob("*/SKILL.md"))
NOT_SKILLS = {"testkit", "tests"}
# Files that each skill keeps its own copy of, because it is linked on its own.
SHARED = ("accread.py", "codemap.py", "gitread.py", "globs.py", "gotest.py", "tree.py",
          "read_settings.py", "start_run.py")
# Names of the older setups that these skills came from.
OLD = re.compile(r"jflow|jun-skills|jun-harness|features?\.(list|toml)|install\.sh|harness/|THIRD_PARTY"
                 r"|skills/jverify/")
# The user starts these by name; a model does not.
BY_NAME = {"correct", "spec-interview", "tdd"}


def front_matter(folder):
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    for line in m.group(1).splitlines() if m else []:
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip().strip('"')
    return out


class Skills(unittest.TestCase):
    def test_every_folder_is_a_skill_or_known(self):
        folders = {p.name for p in ROOT.iterdir() if p.is_dir()}
        self.assertEqual(folders - {p.name for p in SKILLS}, NOT_SKILLS)

    def test_name_and_description(self):
        for folder in SKILLS:
            with self.subTest(skill=folder.name):
                meta = front_matter(folder)
                self.assertEqual(meta.get("name"), folder.name)
                self.assertTrue(40 < len(meta.get("description", "")) <= 1024)

    def test_only_these_wait_for_the_user(self):
        waiting = {p.name for p in SKILLS if front_matter(p).get("disable-model-invocation") == "true"}
        self.assertEqual(waiting, BY_NAME)

    def test_jverify_skills_stay_short(self):
        for folder in SKILLS:
            if folder.name.startswith("jverify-"):
                with self.subTest(skill=folder.name):
                    self.assertLessEqual(len((folder / "SKILL.md").read_text(encoding="utf-8").splitlines()), 100)

    def test_no_older_setup_is_named(self):
        for folder in SKILLS:
            for path in folder.rglob("*"):
                if path.suffix not in {".md", ".py", ".sh", ".yaml", ".toml"} or "runs" in path.parts:
                    continue
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertIsNone(OLD.search(path.read_text(encoding="utf-8")))

    def test_a_named_licence_is_there(self):
        for folder in SKILLS:
            if "LICENSE in this folder" in (folder / "SKILL.md").read_text(encoding="utf-8"):
                with self.subTest(skill=folder.name):
                    self.assertTrue((folder / "LICENSE").is_file())

    def test_shared_files_are_the_same_in_every_skill(self):
        for name in SHARED:
            copies = [p.read_bytes() for p in ROOT.glob(f"*/*/{name}")]
            with self.subTest(file=name):
                self.assertGreater(len(copies), 1)
                self.assertEqual(len(set(copies)), 1, f"copies of {name} differ")

    def test_an_old_python_is_an_error_not_a_fail(self):
        # The system python3 may be older than the skills need; exit 1 would read as "fail".
        python = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
        for script in sorted(ROOT.glob("jverify-*/scripts/*.py")):
            if not script.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3"):
                continue
            with self.subTest(script=script.name):
                r = subprocess.run([python, str(script), "--help"], capture_output=True, text=True)
                self.assertIn(r.returncode, (0, 3), r.stderr)

    def test_the_runner_names_a_test_that_was_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder, "skills")
            for name in ("tests", "making-slides/tests"):
                (root / name).mkdir(parents=True)
            shutil.copy(ROOT / "tests" / "run.sh", root / "tests")
            (root / "making-slides/tests/run.sh").write_text("echo 'SKIPPED [1] a.py:1: no list'; echo '1 passed'\n")
            r = subprocess.run(["bash", str(root / "tests/run.sh"), "making-slides"], capture_output=True, text=True,
                               env={**os.environ, "TMPDIR": folder})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[:2],
                         ["ok       making-slides: 1 passed ", "         SKIPPED [1] a.py:1: no list"])

    def test_both_readmes_name_every_skill(self):
        for readme in ("README.md", "README.ko.md"):
            text = (ROOT / readme).read_text(encoding="utf-8")
            for folder in SKILLS:
                with self.subTest(readme=readme, skill=folder.name):
                    self.assertIn(f"`{folder.name}`", text)


if __name__ == "__main__":
    unittest.main()
