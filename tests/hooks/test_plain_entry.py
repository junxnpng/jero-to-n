"""The guards' plain entry: `guard_*.py --command CMD [--cwd DIR]`, for an agent tool whose hooks
do not speak the Claude Code and Codex JSON. Commands are only given to the guards as text."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[2] / "harness/hooks"


class PlainEntryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.env = dict(os.environ, XDG_STATE_HOME=str(self.tmp / "state"))

    def guard(self, name, *args):
        return subprocess.run([sys.executable, str(HOOKS / f"{name}.py"), *args], capture_output=True,
                              text=True, env=self.env, stdin=subprocess.DEVNULL)

    def test_a_skip_is_exit_2_with_the_reason_and_is_recorded(self):
        result = self.guard("guard_rm", "--command", "rm -rf ~", "--cwd", str(self.tmp))
        self.assertEqual(result.returncode, 2)
        self.assertIn("guard_rm skipped this", result.stderr)
        self.assertTrue(list((self.tmp / "state/harness/skipped").glob("*.jsonl")))

    def test_an_allowed_command_is_exit_0(self):
        result = self.guard("guard_rm", "--command", "rm -rf build", "--cwd", str(self.tmp))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        result = self.guard("guard_git_push", "--command", "git status", "--cwd", str(self.tmp))
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_the_current_folder_is_the_default(self):
        result = self.guard("guard_git_push", "--command", "gh pr merge 1")
        self.assertEqual(result.returncode, 2)

    def test_usage(self):
        self.assertEqual(self.guard("guard_rm", "--command").returncode, 2)


if __name__ == "__main__":
    unittest.main()
