"""Checks that keep the starter workflows honest. Run: tools/run-tests"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, "workflows")
NOT_READY_DIR = os.path.join(WF, "not-ready-yet")


def folders(path):
    return sorted(d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)))


READY = [d for d in folders(WF) if d != "not-ready-yet"]
NOT_READY = folders(NOT_READY_DIR)
SECTIONS = ["What it does", "What it needs", "The sign-in step", "Cost", "Tier",
            "Free forever, and swap-in", "Proof"]


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


class WorkflowTests(unittest.TestCase):
    def readme(self, n):
        return read("workflows", *(["not-ready-yet"] if n in NOT_READY else []), n, "README.md")

    def test_there_are_workflows_and_none_is_in_both_lists(self):
        self.assertTrue(READY + NOT_READY)
        self.assertFalse(set(READY) & set(NOT_READY))

    def test_each_has_all_parts(self):
        for n in READY + NOT_READY:
            r = self.readme(n)
            for s in SECTIONS:
                self.assertIn("## " + s, r, "%s README lacks %s" % (n, s))

    def test_every_proof_shows_real_output_and_labels_made_up_data(self):
        for n in READY + NOT_READY:
            proof = self.readme(n).split("## Proof", 1)[1].split("\n## ", 1)[0]
            self.assertIn("made-up example", proof, n)
            self.assertIn("real output", proof, n)

    def test_only_ready_commands_are_installed_and_match_their_source(self):
        cmds = os.path.join(ROOT, ".claude", "commands")  # git keeps no empty folder: absent means none installed
        self.assertEqual(sorted(os.listdir(cmds)) if os.path.isdir(cmds) else [], [n + ".md" for n in READY])
        for n in READY:
            t = read(".claude", "commands", n + ".md")
            self.assertEqual(read("workflows", n, ".claude", "commands", n + ".md"), t, n)
            self.assertTrue(t.startswith("---\ndescription: "), n)
            self.assertIn("## Workflow: " + n, read("workflows", n, "AGENTS.section.md"))

    def test_not_ready_is_marked_and_has_no_runnable_command(self):
        for base, dirs, files in os.walk(NOT_READY_DIR):
            if ".claude" in os.path.relpath(base, NOT_READY_DIR).split(os.sep):
                self.assertEqual(files, [], base)
        for n in NOT_READY:
            self.assertIn("> **Not ready yet.**", self.readme(n), n)
            self.assertTrue(os.path.isfile(os.path.join(NOT_READY_DIR, n, "command.md")), n)

    def test_agents_template_lists_ready_ones_only(self):
        t = read("templates", "AGENTS.md")
        for n in READY:
            self.assertIn("`%s`" % n, t)
        for n in NOT_READY:
            self.assertNotIn("`%s`" % n, t)

    def test_index_has_each_workflow_under_the_right_heading(self):
        ready, rest = read("workflows", "README.md").split("## Ready", 1)[1].split("## Not ready yet", 1)
        for n in READY:
            self.assertIn("(%s/README.md)" % n, ready)
        for n in NOT_READY:
            self.assertNotIn(n, ready)
            self.assertIn("(not-ready-yet/%s/README.md)" % n, rest)

    def test_removing_a_secret_is_safe_everywhere(self):
        lesson = read("lessons", "04-the-agent-never-holds-secret-values.md")
        for part in ("only copy", "clear yes that it is saved", "git history", "Never write where the value lives"):
            self.assertIn(part, lesson)
        for f in (("method", "memory.md"), ("templates", "CLAUDE.md"), ("templates", "AGENTS.md"),
                  ("workflows", "not-ready-yet", "weekly-review", "command.md"),
                  ("workflows", "not-ready-yet", "weekly-review", "AGENTS.section.md")):
            self.assertIn("Removing a secret you find", read(*f), f)
        bad = re.compile(r"REDACTED - <vault|note only the item's name|Point at the vault item|delete the item too|remove it from the file now", re.I)
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d != ".git"]
            for f in files:
                if f.endswith((".md", ".py", ".sh")) and f != "test_workflows.py":
                    rel = os.path.relpath(os.path.join(base, f), ROOT)
                    self.assertIsNone(bad.search(read(rel)), rel)

    def test_no_old_approval_words_or_unshipped_tools(self):
        banned = re.compile(r"\blove\b|\bokay\b|secret-run|vault-run|vault-find|gpu-queue", re.I)
        skip = {".git"}
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in skip]
            for f in files:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(base, f), ROOT)
                    self.assertIsNone(banned.search(read(rel)), rel)


if __name__ == "__main__":
    unittest.main()
