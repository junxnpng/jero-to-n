"""Static checks of the jflow cards, the flow cards and the policy file."""
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENTS = REPO / "harness/agents"
JFLOW = REPO / "harness/jflow"
ROLES = ("chief", "plan", "test", "work", "review")


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert match, f"{path} has no front matter"
    fields = dict(line.split(":", 1) for line in match.group(1).splitlines())
    return {key.strip(): value.strip() for key, value in fields.items()}, text[match.end():]


class CardsTest(unittest.TestCase):
    def test_role_cards(self):
        for role in ROLES:
            with self.subTest(role):
                fields, body = front_matter(AGENTS / f"jflow-{role}.md")
                self.assertEqual(fields["name"], f"jflow-{role}")
                self.assertIn("Never use as a subagent", fields["description"])
                self.assertIn("## Limits", body)
                # The real ~/.claude may hold another version, and a card is for every agent tool:
                # no settings folder and no tool command in it.
                self.assertNotIn("~/.claude", body)
                self.assertNotIn("$HOME/.claude/jflow", body)
                for word in ("<cfg>", "claude --", "claude -p", "codex exec", "claude agents", "pgrep"):
                    self.assertNotIn(word, body)
                if role != "chief":
                    self.assertNotIn("CLAUDE_CONFIG_DIR", body)

    def test_review_cannot_edit(self):
        fields, _ = front_matter(AGENTS / "jflow-review.md")
        self.assertEqual(fields["tools"], "Read, Grep, Glob, Bash, Write")

    def test_cards_say_only_kinds_of_the_contract(self):
        kinds = json.loads((JFLOW / "ledger-kinds.json").read_text(encoding="utf-8"))["kinds"]
        chief = (AGENTS / "jflow-chief.md").read_text(encoding="utf-8")
        said = set(re.findall(r"\bsay (?:a )?`([a-z]+(?:\.[a-z]+)?)", chief))
        self.assertGreater(len(said), 15)
        for kind in said:
            with self.subTest(kind):
                self.assertIn(kind, kinds)
                self.assertIn("chief", kinds[kind]["by"])
        for role in ("plan", "test", "work", "review"):
            text = (AGENTS / f"jflow-{role}.md").read_text(encoding="utf-8")
            self.assertNotIn('"job":"<job>"', text)  # no hand-made JSON lines
            found = re.findall(r"say --by (\w+) ([a-z]+(?:\.[a-z]+)?) ", text)
            self.assertTrue(found, role)
            for by, kind in found:
                with self.subTest(role=role, kind=kind):
                    self.assertEqual(by, role)
                    self.assertIn(role, kinds[kind]["by"])
                    self.assertIsNot(kinds[kind].get("say"), False)
        for kind, rule in kinds.items():  # the script-only kinds are the ones the script writes
            if rule.get("say") is False:
                script = "".join((JFLOW / n).read_text(encoding="utf-8") for n in ("jflow.py", "jflow_folder.py"))
                self.assertIn(f'"{kind}"', script)

    def test_nodes_go_through_jflow_node(self):
        chief = (AGENTS / "jflow-chief.md").read_text(encoding="utf-8")
        self.assertIn("nodes.json", chief)
        self.assertIn("sudo (true or false)", chief)
        for card in ("plan", "test", "work"):
            with self.subTest(card):
                self.assertIn("<jflow> node <node> --", (AGENTS / f"jflow-{card}.md").read_text(encoding="utf-8"))
        for card in ("test", "work"):
            self.assertIn("Never ssh to a node yourself", (AGENTS / f"jflow-{card}.md").read_text(encoding="utf-8"))

    def test_flow_card(self):
        fields, body = front_matter(JFLOW / "flows/code.md")
        self.assertEqual(fields["name"], "code")
        self.assertEqual(fields["types"], "feature, fix, refactor, perf")
        for section in ("plan", "test", "work", "review", "report"):
            self.assertIn(f"\n## {section}\n", body)
        for kind in fields["types"].split(", ")[1:]:
            self.assertGreaterEqual(body.count(f"\n`{kind}`:"), 3, kind)

    def test_research_flow_card(self):
        fields, body = front_matter(JFLOW / "flows/research.md")
        self.assertEqual((fields["name"], fields["pin"], fields["exits"]), ("research", "hash", "none, file, vault"))
        self.assertNotIn("test", fields["steps"])
        for section in ("plan", "work", "review", "report"):
            self.assertIn(f"\n## {section}\n", body)
        for kind in fields["types"].split(", "):
            self.assertEqual(body.count(f"\n`{kind}`:"), 3, kind)

    def test_policy(self):
        policy = json.loads((JFLOW / "policy.json").read_text(encoding="utf-8"))
        self.assertTrue((JFLOW / "engines" / f"{policy['engine']}.json").is_file())
        self.assertFalse({"roles", "codex", "max_live_sessions"} & set(policy))  # models live in engine files
        chief = (AGENTS / "jflow-chief.md").read_text(encoding="utf-8")
        for action in ("start", "wait", "wake", "stop", "list", "last"):
            self.assertIn(f"<s> {action}", chief)
        for key in ("stall_minutes", "max_review_rounds", "max_restarts", "ci_wait_minutes", "max_ci_fixes",
                    "max_branch_length"):
            self.assertIsInstance(policy[key], int)
        self.assertIn("max_branch_length", (AGENTS / "jflow-chief.md").read_text(encoding="utf-8"))

    def test_engine_files(self):
        known = {"message", "model", "effort", "job_folder", "home", "answer_file", "session_id"}
        engines = sorted((JFLOW / "engines").glob("*.json"))
        self.assertEqual([e.stem for e in engines], ["claude", "codex"])
        for path in engines:
            with self.subTest(path.name):
                engine = json.loads(path.read_text(encoding="utf-8"))
                self.assertTrue(engine["about"])
                self.assertLessEqual(set(engine["roles"]), {"plan", "test", "work", "review"})
                self.assertIsInstance(engine["max_live"], int)
                re.compile(engine["session_id"])
                for name in ("start", "resume", "readonly_start"):
                    if name not in engine:
                        continue
                    text = json.dumps(engine[name])
                    self.assertLessEqual(set(re.findall(r"\{(\w+)\}", text)), known)
                    self.assertIn("{message}", text)
                self.assertIn("{session_id}", json.dumps(engine.get("resume", "{session_id}")))
                self.assertIn("{answer_file}", json.dumps(engine.get("readonly_start", "{answer_file}")))

    def test_gh_commands_name_the_host(self):
        # chief runs gh outside any repository, where gh takes github.com unless the command names
        # the host: a pull request address, --repo <host>/<owner>/<name> or --hostname.
        for role in ROLES:
            text = (AGENTS / f"jflow-{role}.md").read_text(encoding="utf-8")
            for command in re.findall(r"`[^`\n]*\bgh (?:pr|run|api) [^`]*<[^`]*`", text):  # with arguments
                with self.subTest(command):
                    self.assertRegex(command, r"<url>|--repo <target>|--hostname <host>")
            self.assertNotIn("<owner/name>", text)
        chief = (AGENTS / "jflow-chief.md").read_text(encoding="utf-8")
        self.assertIn("`<host>/<owner>/<name>`", chief)

    def test_links_into_the_settings_folder(self):
        self.assertTrue((REPO / "claude/agents/jflow-chief.md").is_file())
        self.assertTrue((REPO / "claude/jflow/jflow.py").is_file())
        self.assertTrue((REPO / "claude/jflow/flows/code.md").is_file())


if __name__ == "__main__":
    unittest.main()
