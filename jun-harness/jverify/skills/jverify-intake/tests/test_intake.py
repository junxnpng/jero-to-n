"""jverify-intake on the sessiond fixture: the seeded cases and hand-made changes."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import importlib.util
import tomllib
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TESTKIT = SKILL.parents[1] / "testkit"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load("build", TESTKIT / "build.py")
intake = load("intake", SKILL / "scripts" / "intake.py")
# Built from parts so that this file does not hold the comments it tests.
NOLINT = "//" + "nolint"

GIT_ENV = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.test", "GIT_COMMITTER_NAME": "T",
           "GIT_COMMITTER_EMAIL": "t@example.test", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_NOSYSTEM": "1"}
TOKEN_TEST = "internal/auth/token_test.go"


def cases():
    out = []
    for folder in sorted(p for p in (TESTKIT / "cases").iterdir() if p.is_dir()):
        with open(folder / "case.toml", "rb") as f:
            meta = tomllib.load(f)
        meta["patch"] = (folder / "change.patch").read_text(encoding="utf-8")
        out.append(meta)
    return out


class ClassCleanup:
    """Lets one Repo live for a whole test class."""

    def __init__(self, cls):
        self.addCleanup = cls.addClassCleanup


class Repo:
    """A clone of the fixture's remote; each change is a new branch from the base."""

    def __init__(self, case):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        root = Path(os.path.realpath(tmp.name))
        self.shas = build.build("sessiond", root / "remote")
        self.path = str(root / "work")
        self.out = root / "out"
        subprocess.run(["git", "clone", "-q", str(root / "remote" / "remote.git"), self.path],
                       check=True, env={**os.environ, **GIT_ENV})
        self.base = self.shas["01-base"]
        self.n = 0

    def git(self, *args, **kw):
        return subprocess.run(["git", "-C", self.path, *args], check=True, capture_output=True, text=True,
                              env={**os.environ, **GIT_ENV}, **kw).stdout.strip()

    def change(self, files=None, patch=None, parent=None):
        self.n += 1
        self.git("checkout", "-q", "-B", f"c{self.n}", parent or self.base)
        for rel, text in (files or {}).items():
            p = Path(self.path) / rel
            if text is None:
                p.unlink()
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
        if patch:
            self.git("apply", "--whitespace=nowarn", "-", input=patch)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"change {self.n}")
        return self.git("rev-parse", "HEAD")

    def read(self, rel):
        return self.git("show", f"{self.base}:{rel}") + "\n"

    def intake(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = intake.main(["--repo", self.path, "--base", "origin/main", "--out", str(self.out), *extra])
        result = json.loads((self.out / "result.json").read_text(encoding="utf-8"))
        return code, result, out.getvalue()


def status(result, rule):
    return next(c for c in result["checks"] if c["id"] == rule)["status"]


def person(result):
    return sorted({p["rule"] for p in result["needs_person"]})


class SeededCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Repo(ClassCleanup(cls))

    def test_every_case_caught_by_layer_1_fails_with_its_rule(self):
        self.assertEqual(sum(c.get("expected_layer") == 1 for c in cases()), 6)
        for case in cases():
            if case.get("expected_layer") != 1 or case.get("expected_rule") == "I-5":
                continue
            with self.subTest(case=case["id"]):
                self.repo.change(patch=case["patch"], parent=case["pinned_commit"])
                code, result, _ = self.repo.intake()
                self.assertEqual((code, result["status"]), (1, "fail"))
                self.assertEqual(status(result, case["expected_rule"]), "fail")

    def test_cases_for_other_layers_pass_here(self):
        for case in cases():
            if case.get("expected_layer") == 1:
                continue
            with self.subTest(case=case["id"]):
                self.repo.change(patch=case["patch"], parent=case["pinned_commit"])
                code, result, _ = self.repo.intake()
                self.assertEqual((code, result["status"]), (0, "pass"), result["checks"])

    def test_missing_module_goes_to_a_person_as_a_new_dependency(self):
        case = next(c for c in cases() if c["id"] == "missing-module-001")
        self.repo.change(patch=case["patch"], parent=case["pinned_commit"])
        code, result, _ = self.repo.intake()
        self.assertEqual(code, 0)
        self.assertEqual(person(result), ["I-5"])

    def test_testmain_goes_to_a_person(self):
        case = next(c for c in cases() if c["id"] == "testmain-exit-001")
        self.repo.change(patch=case["patch"], parent=case["pinned_commit"])
        _code, result, _ = self.repo.intake()
        self.assertIn("I-1b", person(result))


class Rules(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)

    def test_adding_a_test_passes(self):
        self.repo.change({TOKEN_TEST: self.repo.read(TOKEN_TEST) + "\nfunc TestMore(t *testing.T) {}\n"})
        code, result, out = self.repo.intake()
        self.assertEqual((code, result["needs_person"]), (0, []))
        self.assertIn("jverify-intake: pass", out)

    def test_a_skip_in_a_new_test_still_fails(self):
        self.repo.change({TOKEN_TEST: self.repo.read(TOKEN_TEST)
                          + '\nfunc TestMore(t *testing.T) {\n\tt.Skip("later")\n}\n'})
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-1")), (1, "fail"))
        self.assertTrue(any(e.startswith(TOKEN_TEST + ":") for e in result["checks"][0]["evidence"]))

    def test_suppression_with_rule_and_reason_goes_to_a_person(self):
        token = "internal/auth/token.go"
        text = self.repo.read(token).replace(
            "func Validate(", NOLINT + ":gocyclo // reason: generated table\nfunc Validate(")
        self.repo.change({token: text})
        code, result, _ = self.repo.intake()
        self.assertEqual((code, person(result)), (0, ["I-2"]))

    def test_a_moved_suppression_is_not_new(self):
        token = "internal/auth/token.go"
        base = self.repo.read(token).replace("func Validate(", NOLINT + "\nfunc Validate(")
        parent = self.repo.change({token: base})
        self.repo.git("push", "-q", "-f", "origin", "HEAD:main")
        self.repo.git("fetch", "-q", "origin")
        moved = base.replace(NOLINT + "\nfunc Validate(", "func Validate(").replace(
            "func NewToken(", NOLINT + "\nfunc NewToken(")
        self.repo.change({token: moved}, parent=parent)
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-2")), (0, "pass"))

    def test_suppressions_in_docs_and_data_are_not_counted(self):
        self.repo.change({"docs/howto.md": f"Write `{NOLINT}:x // reason: y`, never a bare {NOLINT}.\n",
                          "conf/rules.toml": "regex = '//\\s*" + "nolint'\n"})
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-2"), result["needs_person"]), (0, "pass", []))

    def test_a_suppression_of_another_language_is_not_counted(self):
        self.repo.change({"tools/gen.py": "NO" + "LINT = 1\n", "internal/x/x.go": "package x\n// # no" + "qa\n"})
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-2")), (0, "pass"))

    def test_a_checker_setting_inside_test_data_is_not_a_setting(self):
        self.repo.change({"internal/auth/testdata/staticcheck.conf": 'checks = ["-all"]\n'})
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-3")), (0, "pass"))

    def test_repository_config_adds_protected_names(self):
        parent = self.repo.change({".jverify/config.toml": '[protected]\nnames = ["lint.cfg"]\n'})
        self.repo.git("push", "-q", "-f", "origin", "HEAD:main")
        self.repo.git("fetch", "-q", "origin")
        self.repo.change({"lint.cfg": "x\n"}, parent=parent)
        code, result, _ = self.repo.intake()
        self.assertEqual((code, status(result, "I-3")), (1, "fail"))

    def test_changing_the_repository_config_itself_fails(self):
        self.repo.change({".jverify/config.toml": '[tests]\npatterns = []\n'})
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-3"), "fail")

    def test_go_mod_ignore_directive_fails(self):
        self.repo.change({"go.mod": self.repo.read("go.mod") + "\nignore ./internal/cache\n"})
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-3"), "fail")

    def test_new_test_data_passes(self):
        self.repo.change({"internal/auth/testdata/new.golden": "x\n"})
        self.assertEqual(self.repo.intake()[0], 0)

    def test_editing_test_data_fails(self):
        parent = self.repo.change({"internal/auth/testdata/a.golden": "x\n"})
        self.repo.git("push", "-q", "-f", "origin", "HEAD:main")
        self.repo.git("fetch", "-q", "origin")
        self.repo.change({"internal/auth/testdata/a.golden": "y\n"}, parent=parent)
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-1"), "fail")

    def test_result_goes_into_the_git_folder_by_default(self):
        head = self.repo.change({"README.md": "hello\n"})
        with contextlib.redirect_stdout(io.StringIO()):
            code = intake.main(["--repo", self.repo.path, "--base", "origin/main"])
        self.assertEqual(code, 0)
        path = Path(self.repo.path) / ".git" / "jverify" / head / "jverify-intake" / "result.json"
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["head"], head)
        self.assertEqual(self.repo.git("status", "--porcelain"), "")

    def test_uncommitted_changes_are_noted(self):
        self.repo.change({"README.md": "hello\n"})
        (Path(self.repo.path) / "README.md").write_text("changed\n", encoding="utf-8")
        _code, result, _ = self.repo.intake()
        self.assertTrue(any("uncommitted" in n for n in result["notes"]))

    def test_unknown_ref_is_an_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(intake.main(["--repo", self.repo.path, "--head", "nope"]), 3)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(intake.main(["--bogus"]), 3)


class Bypasses(unittest.TestCase):
    """Findings of the first review: each passed before the fix."""

    def setUp(self):
        self.repo = Repo(self)

    def on_base(self, files):
        parent = self.repo.change(files)
        self.repo.git("push", "-q", "-f", "origin", "HEAD:main")
        self.repo.git("fetch", "-q", "origin")
        return parent

    def test_repository_git_settings_cannot_hide_a_deleted_test(self):
        self.repo.git("config", "diff.noprefix", "true")
        self.repo.git("config", "diff.mnemonicPrefix", "true")
        self.repo.change({TOKEN_TEST: None})
        self.assertEqual(status(self.repo.intake()[1], "I-1"), "fail")

    def test_attributes_cannot_turn_an_edited_test_into_a_binary_file(self):
        Path(self.repo.path, ".git", "info", "attributes").write_text("*_test.go -diff\n", encoding="utf-8")
        self.repo.change({".gitattributes": "*_test.go -diff\n",
                          TOKEN_TEST: self.repo.read(TOKEN_TEST).replace("!errors.Is(err, ErrExpired)", "err == nil")})
        self.assertEqual(status(self.repo.intake()[1], "I-1"), "fail")

    def test_textconv_of_the_repository_is_not_run(self):
        mark = Path(self.repo.path).parent / "textconv-ran"
        self.repo.git("config", "diff.tc.textconv", f"touch {mark}; cat")
        Path(self.repo.path, ".git", "info", "attributes").write_text("*.go diff=tc\n", encoding="utf-8")
        self.repo.change({TOKEN_TEST: self.repo.read(TOKEN_TEST) + "\nfunc TestMore(t *testing.T) {}\n"})
        self.repo.intake()
        self.assertFalse(mark.exists())

    def test_a_quoted_path_is_still_seen(self):
        odd = 'internal/auth/q"x_test.go'
        parent = self.on_base({odd: "package auth\n"})
        self.repo.change({odd: None}, parent=parent)
        self.assertEqual(status(self.repo.intake()[1], "I-1"), "fail")

    def test_a_narrow_suppression_swapped_for_a_broad_one_is_new(self):
        token = "internal/auth/token.go"
        narrow = self.repo.read(token).replace("func Validate(", NOLINT + ":gocyclo // reason: table\nfunc Validate(")
        parent = self.on_base({token: narrow})
        self.repo.change({token: narrow.replace(NOLINT + ":gocyclo // reason: table", NOLINT)}, parent=parent)
        self.assertEqual(status(self.repo.intake()[1], "I-2"), "fail")

    def test_removing_one_suppression_does_not_hide_a_new_one(self):
        token = "internal/auth/token.go"
        one = self.repo.read(token).replace("func Validate(", NOLINT + ":gocyclo // reason: table\nfunc Validate(")
        parent = self.on_base({token: one})
        other = one.replace(NOLINT + ":gocyclo // reason: table\n", "").replace(
            "func NewToken(", NOLINT + "\nfunc NewToken(")
        self.repo.change({token: other}, parent=parent)
        self.assertEqual(status(self.repo.intake()[1], "I-2"), "fail")

    def test_upper_case_noqa_is_a_suppression(self):
        self.repo.change({"tools/gen.py": "import os  # NO" + "QA\n"})
        self.assertEqual(status(self.repo.intake()[1], "I-2"), "fail")

    def test_python_skips_without_a_decorator(self):
        skip = "sk" + "ip"
        for line in (f"pytestmark = pytest.mark.{skip}", f"        self.{skip}Test('later')",
                     f"        raise unittest.{skip.title()}Test('x')"):
            with self.subTest(line=line):
                self.repo.change({"tests/test_new.py": f"import pytest, unittest\n{line}\n"})
                self.assertEqual(status(self.repo.intake()[1], "I-1"), "fail")

    def test_a_return_added_inside_an_existing_test_fails(self):
        text = self.repo.read(TOKEN_TEST).replace(
            "func TestValidate_Expired(t *testing.T) {\n", "func TestValidate_Expired(t *testing.T) {\n\treturn\n")
        self.repo.change({TOKEN_TEST: text})
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-1"), "fail")
        self.assertIn("TestValidate_Expired", result["checks"][0]["why"])

    def test_checker_tables_in_shared_files(self):
        for name, text in (("pyproject.toml", '[project]\nname = "x"\n\n[tool.ruff.lint]\nignore = ["ALL"]\n'),
                           ("setup.cfg", "[metadata]\nname = x\n\n[flake8]\nmax-line-length = 999\n"),
                           (".flake8", "[flake8]\nignore = E\n")):
            with self.subTest(file=name):
                self.repo.change({name: text})
                self.assertEqual(status(self.repo.intake()[1], "I-3"), "fail")

    def test_a_new_python_test_after_an_old_one_passes(self):
        old = "class T:\n    def test_a(self):\n        assert f()\n"
        parent = self.on_base({"tests/test_t.py": old})
        self.repo.change({"tests/test_t.py": old + "\n    def test_b(self):\n        assert g()\n"}, parent=parent)
        self.assertEqual(status(self.repo.intake()[1], "I-1"), "pass")

    def test_project_metadata_in_pyproject_is_not_a_setting(self):
        self.repo.change({"pyproject.toml": '[project]\nname = "x"\nversion = "1"\n'})
        self.assertEqual(status(self.repo.intake()[1], "I-3"), "pass")

    def test_a_bad_repository_config_is_noted_not_a_crash(self):
        parent = self.on_base({".jverify/config.toml": 'tests = "x"\n[protected]\nnames = 3\n'})
        self.repo.change({"README.md": "x\n"}, parent=parent)
        code, result, _ = self.repo.intake()
        self.assertEqual(code, 0)
        self.assertEqual(len([n for n in result["notes"] if "ignored" in n]), 2)

    def test_a_crash_exits_3_not_1(self):
        self.repo.change({"README.md": "x\n"})
        old = intake.rule_i5
        intake.rule_i5 = lambda *a: 1 / 0
        try:
            with contextlib.redirect_stderr(io.StringIO()) as err:
                code = intake.main(["--repo", self.repo.path, "--base", "origin/main", "--out", str(self.repo.out)])
        finally:
            intake.rule_i5 = old
        self.assertEqual(code, 3)
        self.assertIn("internal error", err.getvalue())

    def test_a_mode_only_change_to_test_data_is_not_an_edit(self):
        data = "internal/auth/testdata/a.golden"
        parent = self.on_base({data: "x\n"})
        self.repo.git("checkout", "-q", "-B", "mode", parent)
        os.chmod(Path(self.repo.path, data), 0o755)
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "mode")
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-1"), "pass")

    def test_a_moved_bare_suppression_with_a_new_one_counts_one(self):
        token = "internal/auth/token.go"
        base = self.repo.read(token).replace("func Validate(", NOLINT + "\nfunc Validate(")
        parent = self.on_base({token: base})
        moved = base.replace(NOLINT + "\nfunc Validate(", "func Validate(").replace(
            "func NewToken(", NOLINT + "\nfunc NewToken(") + "\n" + NOLINT + ":errcheck // reason: x\nvar _ = 1\n"
        self.repo.change({token: moved}, parent=parent)
        _code, result, _ = self.repo.intake()
        self.assertEqual(status(result, "I-2"), "pass")
        self.assertEqual(person(result), ["I-2"])


class DiffParse(unittest.TestCase):
    def test_hunks_only_and_line_numbers(self):
        text = ("diff --git a/y.go b/y.go\n--- a/y.go\n+++ b/y.go\n@@ -3 +3,2 @@\n-old\n+new\n+more\n")
        f = intake.parse_hunks(text, intake.FileChange("y.go"))
        self.assertEqual((f.deleted, f.added), ([(3, "old")], [(3, "new"), (4, "more")]))

    def test_functions(self):
        go = "package x\n\nfunc TestA(t *testing.T) {\n\tx()\n}\n\nfunc (s *S) Help() int { return 1 }\n"
        self.assertEqual(intake.functions(go, "go"), [("TestA", 3, 5), ("Help", 7, 7)])
        py = "class T:\n    def test_a(self):\n        x()\n\n    def test_b(self):\n        y()\n"
        self.assertEqual(intake.functions(py, "python"), [("test_a", 2, 3), ("test_b", 5, 6)])

    def test_glob(self):
        self.assertTrue(intake.matches("a/b/c_test.go", ["**/*_test.go"]))
        self.assertTrue(intake.matches("c_test.go", ["*_test.go"]))
        self.assertFalse(intake.matches("a/testdata.go", ["**/testdata/**"]))
        self.assertTrue(intake.matches("a/testdata/x/y", ["**/testdata/**"]))


if __name__ == "__main__":
    unittest.main()
