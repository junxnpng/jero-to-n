#!/usr/bin/env python3
"""Tests of scripts/hooks. Runs none of the commands in the samples.

usage: python3 scripts/test-hooks.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOOKS = Path(__file__).resolve().parent / "hooks"
HOME = "/Users/somebody"
# Joined at run time, so that no file holds something that looks like a secret.
FILL = "A1b2C3d4" * 5
TOKEN = "gh" + "p_" + FILL
SECRETS = (
    ("private key block", "-----BEGIN " + "PRIVATE KEY-----"),
    ("private key block", "-----BEGIN OPENSSH " + "PRIVATE KEY-----"),
    ("private key block", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----"),
    ("GitHub token", TOKEN),
    ("GitHub token", "github" + "_pat_" + FILL),
    ("GitLab token", "gl" + "pat-" + FILL),
    ("Slack token", "xox" + "b-" + FILL),
    ("AWS access key id", "AK" + "IA" + "A1B2C3D4" * 2),
    ("Anthropic API key", "sk-" + "ant-" + FILL),
    ("OpenAI API key", "sk-" + "proj-" + FILL),
    ("OpenAI API key", "sk" + "-" + FILL),
    ("Google API key", "AI" + "za" + FILL[:35]),
    ("Hugging Face token", "h" + "f_" + FILL),
    ("Bearer token", "Bearer " + FILL),
    ("Bearer token", "bearer " + FILL),
)


def hook(name, data, home=HOME):
    # The hook's own folder is another one than that of the call.
    env = {"PATH": os.environ["PATH"], "HOME": home, "PWD": home, "OLDPWD": home, "PYTHONDONTWRITEBYTECODE": "1"}
    text = data if isinstance(data, str) else json.dumps(data)
    return subprocess.run([sys.executable, str(HOOKS / name)], input=text, capture_output=True, text=True,
                          env=env, timeout=20)


def shapes(command, cwd):
    """The same shell command as different tools send it."""
    yield {"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": command}}
    yield {"tool_name": "run_shell_command", "cwd": "/", "tool_input": {"command": command, "dir_path": cwd}}
    yield {"tool_name": "shell", "cwd": cwd, "tool_input": {"command": ["bash", "-lc", command]}}


class Base(unittest.TestCase):
    name = ""

    def check(self, want, commands, cwd="/work/project"):
        calls = [(command, data) for command in commands for data in shapes(command, cwd)]
        with ThreadPoolExecutor(4) as pool:
            runs = list(pool.map(lambda call: hook(self.name, call[1]), calls))
        for (command, data), run in zip(calls, runs):
            with self.subTest(command=command, tool=data["tool_name"]):
                self.assertEqual(run.returncode, want, run.stderr)
                self.assertEqual(bool(run.stderr), want == 2)


class RmGuard(Base):
    name = "rm_guard.py"

    def test_refuses_system_and_home_folders(self):
        self.check(2, (
            "rm -rf /", "rm -rf /*", "rm -r /etc", "sudo rm -rf /usr/lib", "rm -rf /usr/*", "rm -rf ~",
            "rm -rf ~/*", 'rm -rf "$HOME"', "rm -rf ${HOME}/", "rm -rf /Users", "rm -rf /Users/other",
            "rm -rf /home/other", "rm -rf /private/var", "rmdir /System/Library", "ls && rm -rf ..",
            "rm -rf /bin/x", "rm -rf /sbin/x", "rm -rf /lib/x", "rm -rf /lib64/x", "rm -rf /boot/x", "rm -rf /Library/x",
            "rm -rf /users/SOMEBODY", "rm -rf /USR/lib", "rm -rf /system/library/", "rm -rf /USERS/s*",
            "X=/ ; rm -rf $X", 'X=; rm -rf "$X/"', "rm -rf $'/Users/somebody'", "rm -rf //", "rm -rf -- ~"), cwd=HOME + "/project")

    def test_refuses_them_inside_other_commands(self):
        self.check(2, (
            "if true; then rm -rf ~; fi", "for d in a; do rm -rf /; done", "while read p; do rm -rf /etc; done",
            "{ rm -rf ~; }", "test -d x && { rm -rf /usr/lib; }", "! rm -rf ~", "echo a#b; rm -rf ~",
            "f() { rm -rf /; }; f", "(cd x; rm -rf /usr)", "echo $(rm -rf ~)", "echo \"`rm -rf ~`\"",
            "bash -c 'rm -rf ~'", "eval 'rm -rf ~'", "sudo -u me rm -rf /etc", "env -i A=b nice -n 5 rm -rf /etc",
            "timeout 5 rm -rf ~", "echo x > out; rm -rf ~", "rm -rf ~ 2>/dev/null", "ls 2>&1 | rm -rf ~",
            "cat <<EOF\nit's\nEOF\nrm -rf ~", "bash <<'EOF'\nrm -rf /\nEOF", "# it's a comment\nrm -rf ~",
            "cat <<EOF | sh\nrm -rf ~\nEOF", "x=$(cat <<EOF\nit's\nEOF\n); rm -rf ~", "echo $'a\\'b'; rm -rf ~",
            "echo \"${X:-it's}\"; rm -rf ~", "function f { rm -rf ~; }; f", "coproc rm -rf ~",
            "sudo -n rm -rf /usr/lib", "sudo -n -u root rm -rf /usr/lib", "sudo -nu root rm -rf /etc",
            "sudo --user root rm -rf /etc", "sudo -k rm -rf /etc", "sudo -s rm -rf /etc", "sudo -H -n rm -rf ~",
            "doas -n rm -rf /etc", "nice -n 5 rm -rf ~", "timeout -k 5 10 rm -rf ~", "env -u FOO rm -rf ~",
            "command -p rm -rf ~", "time { rm -rf ~; }", "ionice -c 3 rm -rf ~", "setsid -w rm -rf ~",
            "stdbuf -o L rm -rf ~", "caffeinate -i rm -rf ~", "noglob rm -rf ~", "su root -c 'rm -rf /etc'",
            "echo $(echo $(echo $(echo $(echo $(rm -rf ~)))))", "(( x = 1 << 2 ))\nrm -rf ~",
            "for ((i = 0; i < 3; i++)); do rm -rf ~; done", "((cd x); rm -rf ~)",
            "((cd ~; rm -rf *))", "echo $((cd x); (rm -rf ~))", "echo $((1 + $(rm -rf ~)))",
            "(( x = 1 << (2) ))\nrm -rf ~", "echo $((1 << (2)))\nrm -rf ~", "echo $((1 << 2))\nrm -rf ~"))
        self.check(0, ("((cd ~; ls)); rm -rf *", "echo $((1 << 2)); rm -rf build", "x=$(((1 + 2) * 3)); rm -rf /tmp/x/$x"))

    def test_a_home_in_another_place_is_compared_without_case(self):
        for path, want in (("/srv/people/SOMEBODY", 2), ("/srv/People", 2), ("/srv/people/somebody/x", 0), ("/srv/other", 0)):
            data = {"cwd": "/work", "tool_input": {"command": f"rm -rf {path}"}}
            self.assertEqual(hook("rm_guard.py", data, home="/srv/People/Somebody").returncode, want, path)

    def test_a_pattern_is_refused_when_it_names_everything(self):
        self.check(2, (
            "rm -rf /tmp/*", "rm -rf ~/.*", "rm -rf ~/.[!.]*", "rm -rf ~/*/*", "rm -rf /u*", "rm -rf /Users/s*",
            "rm -rf /usr/l*", "rm -rf /*/lib", "rm -rf /u*/*", "rm -rf ~/{*,.*}", "rm -rf ~/{.,}*",
            "rm -rf ~/{*,.[!.]*}", "rm -rf /tmp/{*,.*}", "rm -rf ~/{,}", "rm -rf ~{,/x}", "rm -rf /{usr,etc}"))
        self.check(2, ("rm -rf {*,.*}",), cwd=HOME)
        self.check(0, (
            "rm -f /tmp/*.log", "rm -rf /tmp/myjob-*", "rm -f ~/*.bak", "rm -rf /tmp/myjob-*/*",
            "rm -rf build/*", "rm -rf ~/project/{build,dist}", "rm -rf {build,dist}/*", "rm -rf /tmp/" + "{a,b}" * 20))
        self.check(0, ("rm -f *.log",), cwd="/tmp")
        self.check(0, ("rm -f *.log",), cwd=HOME)

    def test_follows_cd(self):
        self.check(2, ("cd ~ && rm -rf *", "cd / && rm -rf *", "cd ..; rm -rf ./*", "cd; rm -rf *", "cd ../..; rm -rf ."),
                   cwd=HOME + "/project")
        self.check(0, ("(cd ~ && ls); rm -rf *", "cd build && rm -rf *", "cd \"$(mktemp -d)\" && rm -rf *",
                       "cd - && rm -rf *", "pushd && rm -rf *", "popd; rm -rf *"), cwd=HOME + "/project")
        self.check(2, ("pushd ~ && rm -rf *", "cd ~; cd /tmp/work; cd - && rm -rf *",
                       "cd ~; pushd /tmp/work; popd; rm -rf *", "cd ~; (pushd /tmp/work); rm -rf *",
                       "cd ~; pushd /tmp/work; (popd); popd; rm -rf *"))
        self.check(0, ("pushd ~; popd; rm -rf *", "cd ~; pushd /tmp/work; rm -rf *", "cd $(mktemp -d); cd ..; rm -rf *"))

    def test_an_inner_command_is_read_at_its_place(self):
        self.check(2, (
            '(cd ~ && echo "$(rm -rf *)")', "cd ~; x=$(rm -rf * 2>&1); cd /tmp/work", "cd ~; x=`rm -rf *`; cd /tmp/work",
            "D=/etc; echo $(rm -rf $D); D=/tmp/x/y", "cd ~; diff <(rm -rf *) x; cd /tmp/work",
            "(cd ~; bash <<EOF\nrm -rf *\nEOF\n); ls", "cd ~; bash -c 'x=$(rm -rf *)'; cd /tmp/work"))
        self.check(0, ('echo "$(rm -rf *)"; cd ~', "x=$(cd ~; ls); rm -rf *", "D=/tmp/x/y; echo $(rm -rf $D); D=/etc",
                       '(cd ~ && ls); echo "$(rm -rf *)"'))

    def test_knows_the_folder_by_its_variables(self):
        self.check(2, ('cd ~ && rm -rf "$PWD"/*', 'cd ~; cd /tmp/work; rm -rf "$OLDPWD"', 'cd ~; x=$(rm -rf "$PWD")',
                       'cd ~; pushd /tmp/work; rm -rf "$OLDPWD"'))
        self.check(2, ('rm -rf "$PWD"',), cwd=HOME)
        self.check(0, ('cd build && rm -rf "$PWD"/*', 'rm -rf "$PWD/build"', 'rm -rf "$OLDPWD"', '(cd ~); rm -rf "$PWD"/*'),
                   cwd=HOME + "/project")

    def test_a_value_that_cannot_be_known_passes(self):
        self.check(0, (
            'read x; rm -rf "$x"', 'x=/etc; read x; rm -rf "$x"', 'rm -rf "/$(cat name)"', 'rm -rf "$UNSET_FOLDER"/*', "d=$(mktemp -d); rm -rf \"$d/\"", 'rm -rf "/tmp/$NAME"', "rm -rf /tmp/$$",
            'd=$(mktemp -d); rm -rf "$d"', 'tmp=$(mktemp -d) && cp a "$tmp/" && rm -rf "$tmp"',
            'tmp=$(mktemp -d); touch "$tmp/x"; rm -rf "$tmp/x"', 'export OUT=dist && rm -rf "$OUT"',
            'rm -rf "$(git rev-parse --show-toplevel)/build"', 'ROOT=$(git rev-parse --show-toplevel); rm -rf "$ROOT/build"',
            'rm -rf "${OUT:-dist}"', 'rm -rf "$1"', 'for f in a b; do\n  rm -rf "$f"\ndone',
            'while true; do for f in a b; do rm -rf "/tmp/$f"; done; done', 'rm -rf "${DIR:?}/"', 'rm -rf "${DIR:?}"/*'))

    def test_lets_other_deletes_through(self):
        self.check(0, (
            "rm -rf build/out", "rm -rf /tmp/build", "rm -rf ~/project/build", "rm /etc/some.conf",
            "rm -rf /private/tmp/build", "rm -rf /usr/local/lib/thing", "find . -name '*.pyc' -delete",
            "echo rm", "D=build; rm -rf $D/x", "ls /", "cat > x.sh <<'EOF'\nrm -rf /\nEOF", "echo '; rm -rf /'",
            "ls # rm -rf /", "git commit -m \"stop; rm -rf / is refused\""))


class GitPushGuard(Base):
    name = "git_push_guard.py"

    def test_refuses_deleting_and_forcing_a_base_branch(self):
        self.check(2, (
            "git push origin :topic", "git push origin +:refs/heads/topic", "git push --delete origin topic",
            "git push origin -d topic",
            "git push --force origin main", "git push -uf origin master", "git push origin +main",
            "git push --force-with-lease=main origin HEAD:main", "git push -f origin x:refs/heads/main",
            "cd x && git -C y push --repo=origin -f main", "git push -f origin heads/main", "git push origin :refs/tags/v1"))

    def test_refuses_them_inside_other_commands(self):
        self.check(2, (
            "if true; then git push -f origin main; fi", "{ git push --force origin main; }",
            "! git push -f origin main", "for r in origin; do git push $r :topic; done",
            "echo a#b; git push -f origin main", "sudo -u me git push -f origin main",
            "env -i git push -f origin main", "B=main; git push -f origin $B", "sudo -n git push -f origin main",
            "function p { git push -f origin main; }; p",
            "git commit -m \"$(cat <<'EOF'\nIt's fixed\nEOF\n)\" && git push -f origin main",
            "git commit -m \"$(cat <<'EOF'\nAdd f(x\nEOF\n)\" && git push -f origin main"))
        self.check(0, ("cat > x.sh <<'EOF'\ngit push -f origin main\nEOF",
                       "git commit -m \"$(cat <<'EOF'\nIt's fixed: git push -f origin main\nEOF\n)\" && git push origin topic"))

    def test_lets_other_pushes_through(self):
        self.check(0, (
            "git push", "git push origin main", "git push -u origin topic", "git push --force origin topic",
            "git push origin :", "git push -o ci.skip origin topic", "git push origin HEAD:topic",
            "git push origin main:topic --force-with-lease", "git commit -m 'push --force main'",
            "echo 'git push -f origin main'", "git push 'origin"))

    def test_a_force_push_without_a_branch_goes_to_the_one_checked_out(self):
        with tempfile.TemporaryDirectory() as folder:
            for branch, want in (("main", 2), ("topic", 0)):
                repo = os.path.join(folder, branch)
                subprocess.run(["git", "init", "-q", repo], check=True)
                subprocess.run(["git", "-C", repo, "symbolic-ref", "HEAD", "refs/heads/" + branch], check=True)
                self.check(want, ("git push --force", "git push -f origin HEAD", "git push -f origin @"), cwd=repo)
                self.check(want, (f"cd {repo} && git push -f", f"cd {repo}; out=$(git push --force 2>&1); cd -",
                                  f"(cd {repo} && out=$(git push -f 2>&1); echo \"$out\")"))
                self.check(want, (f"git -C {branch} push -f",), cwd=folder)


class SecretGuard(unittest.TestCase):
    def calls(self, text):
        """Writing the text, as different tools send it."""
        patch = f"*** Begin Patch\n*** Add File: x\n+{text}\n*** End Patch"
        for name, value in (
                ("Write", {"file_path": "/x", "content": f"t = {text}"}),
                ("Edit", {"file_path": "/x", "old_string": "a", "new_string": text}),
                ("MultiEdit", {"file_path": "/x", "edits": [{"old_string": "a", "new_string": text}]}),
                ("NotebookEdit", {"notebook_path": "/x", "new_source": text}),
                ("write_file", {"file_path": "/x", "content": text}),
                ("apply_patch", {"command": patch}),
                ("Bash", {"command": f"echo 'X: {text}'"})):
            yield {"tool_name": name, "tool_input": value}

    def test_refuses_a_secret_and_does_not_print_it(self):
        calls = [(kind, secret, data) for kind, secret in SECRETS for data in self.calls(secret)]
        with ThreadPoolExecutor(4) as pool:
            runs = list(pool.map(lambda call: hook("secret_guard.py", call[2]), calls))
        for (kind, secret, data), run in zip(calls, runs):
            with self.subTest(kind=kind, tool=data["tool_name"]):
                self.assertEqual(run.returncode, 2)
                self.assertIn(f"({kind})", run.stderr)
                self.assertNotIn(secret, run.stdout + run.stderr)

    def test_lets_clean_text_and_removing_a_secret_through(self):
        patch = f"*** Begin Patch\n*** Update File: x\n-{TOKEN}\n+clean\n*** End Patch"
        removing = [{"tool_input": {"file_path": "/x", "old_string": TOKEN, "new_string": ""}},
                    {"tool_input": {"command": patch}}]
        sentence = "Bearer " + "authentication-and-authorization"
        for data in [*self.calls("$MY_TOKEN"), *self.calls(sentence), *removing]:
            with self.subTest(tool=data.get("tool_name")):
                self.assertEqual(hook("secret_guard.py", data).returncode, 0)


class Input(unittest.TestCase):
    def test_a_patch_is_text_and_not_a_command(self):
        for name, line in (("rm_guard.py", "rm -rf /"), ("git_push_guard.py", "git push origin :x")):
            data = {"tool_input": {"command": f"*** Begin Patch\n+{line}\n*** End Patch"}}
            self.assertEqual(hook(name, data).returncode, 0)

    def test_what_cannot_be_read_passes_without_a_traceback(self):
        for name in ("rm_guard.py", "git_push_guard.py", "secret_guard.py"):
            for data in ("", "no json", "[]", "{}", '{"tool_input": null}', '{"tool_input": {"command": 5}}',
                         {"tool_input": {"command": "rm 'x; git push"}}, "[" * 100000,
                         {"tool_input": {"command": "rm x; git push " + "$(" * 2000}},
                         {"tool_input": {"command": "rm x; git push " + "${A:-" * 2000 + "}" * 2000}},
                         {"cwd": 5, "tool_input": {"command": "rm x; git push", "dir_path": 5}}):
                run = hook(name, data)
                self.assertEqual((run.returncode, run.stderr), (0, ""), (name, data))

    def test_works_through_a_link(self):
        with tempfile.TemporaryDirectory() as folder:
            link = os.path.join(folder, "rm_guard.py")
            os.symlink(HOOKS / "rm_guard.py", link)
            run = subprocess.run([sys.executable, link], input='{"tool_input": {"command": "rm -rf /"}}',
                                 capture_output=True, text=True,
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            self.assertEqual(run.returncode, 2, run.stderr)


if __name__ == "__main__":
    unittest.main()
