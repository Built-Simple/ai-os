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
        # our own pages: what somebody writes in notes/, memory/ or todo/ is theirs
        for top in ("templates", "lessons", "guide", "method", "workflows", "recipes", "tool-library", "setup", "profiles"):
            for base, dirs, files in os.walk(os.path.join(ROOT, top)):
                for f in files:
                    if f.endswith((".md", ".py", ".sh")):
                        rel = os.path.relpath(os.path.join(base, f), ROOT)
                        self.assertIsNone(bad.search(read(rel)), rel)

    def test_the_job_runs_in_the_templates_own_repo_only(self):
        # A repo made from the template gets the workflow file as well. One condition, on the job, before anything runs.
        wf = os.path.join(ROOT, ".github", "workflows")
        self.assertEqual(os.listdir(wf), ["tests.yml"])
        lines = read(".github", "workflows", "tests.yml").split("\n")
        jobs = lines.index("jobs:")
        names = [line for line in lines[jobs + 1:] if re.match(r"  \S", line)]
        self.assertEqual(names, ["  run-tests:"])
        job = lines[lines.index("  run-tests:") + 1:]
        conditions = [line for line in job if re.match(r"\s*(- )?if:", line)]
        self.assertEqual(conditions, ["    if: github.repository == 'Built-Simple/ai-os'"])
        self.assertLess(job.index(conditions[0]), job.index("    steps:"))

    def test_every_recipe_is_in_the_readme_once_and_the_count_is_right(self):
        # ours by name: somebody's own recipe in their own repo is their business
        ours = ["agent-email", "crm-connectors", "crm-free", "drive-for-big-files", "git-as-bus", "new-employee-accounts", "remote-control", "reorder-check", "supplier-catalog-mcp"]
        t = read("README.md")
        self.assertEqual(t.count("- `recipes/"), 1)
        for n in ours:
            self.assertEqual(t.count("`%s/`" % n), 1, n)
            self.assertTrue(os.path.isdir(os.path.join(ROOT, "recipes", n)), n)
        self.assertIn("nine of them", t)
        self.assertEqual(len(ours), 9)

    def test_no_page_says_what_is_not_so(self):
        for f, bad in ((("GETTING-STARTED.md",), ("workflows we have built and use", "from the list in `profiles", "Text only here", "harness", "the only wiring")),
                       (("README.md",), ("clean-room", "throwaway Linux", "generated from one source")),
                       (("guide", "alternatives.md"), ("The template generates",)), (("templates", "AGENTS.md"), ("generated from it",))):
            t = " ".join(read(*f).split())
            for b in bad:
                self.assertNotIn(b, t, f)
        self.assertIn("](../GETTING-STARTED.md)", read("guide", "README.md").split("**Start:**")[0])
        for n in ("codex", "gemini", "opencode", "goose"):
            self.assertIn("`%s`" % n, read("GETTING-STARTED.md"))
            self.assertIn("  %s)" % n, read("install.sh"))

    def test_no_page_promises_a_tool_the_template_does_not_have(self):
        for f in (("GETTING-STARTED.md",), ("guide", "0.1-what-your-ai-business-is.md")):
            t = " ".join(read(*f).split())
            self.assertNotIn("encrypted backup", t, f)
            self.assertNotIn("without ever seeing", t, f)
            self.assertIn("isn't in the template yet", t, f)


if __name__ == "__main__":
    unittest.main()
