"""Tests for tools/check-history, run the way CI runs it. Run: tools/run-tests"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "check-history")
US = ("Built-Simple", "info@built-simple.ai")


class History(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="aios-hist-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.g("init", "-q", "-b", "main")
        self.c("first")

    def g(self, *a, env=None, ok=True):
        e = {"PATH": os.environ["PATH"], "HOME": self.d, "GIT_CONFIG_NOSYSTEM": "1"}
        e.update(env or {})
        p = subprocess.run(["git", "-C", self.d] + list(a), env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if ok and p.returncode:
            raise RuntimeError(p.stdout)
        return p.stdout.decode()

    def c(self, msg, a=US, c=US):
        self.g("commit", "-q", "--allow-empty", "--cleanup=verbatim", "-m", msg,
               env={"GIT_AUTHOR_NAME": a[0], "GIT_AUTHOR_EMAIL": a[1], "GIT_COMMITTER_NAME": c[0], "GIT_COMMITTER_EMAIL": c[1]})

    def run_it(self, *a):
        p = subprocess.run([sys.executable, TOOL] + list(a), cwd=self.d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env={"PATH": os.environ["PATH"], "HOME": self.d, "GIT_CONFIG_NOSYSTEM": "1"})
        return p.returncode, p.stdout.decode()

    def test_ours_and_githubs_pass(self):
        gh = ("GitHub", "noreply@github.com")
        for a, c in ((US, US), (US, gh), (("Built-Simple", "12+Built-Simple@users.noreply.github.com"), gh), (("Pat", "12+pat-x@users.noreply.github.com"), gh),
                     (("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com"), US)):
            self.c("fine", a, c)
        for m in ("x\n\nCo-Authored-By: Claude <noreply@anthropic.com>", "x\n\nCo-authored-by: Built-Simple <info@built-simple.ai>", "read by a person"):
            self.c(m)
        rc, o = self.run_it()
        self.assertEqual(rc, 0, o)
        self.assertIn("9 commits checked, 0 refused", o)

    def test_other_peoples_addresses_are_not_refused_and_not_printed(self):
        for who in (("Pat Doe", "pat.doe@mail.test"), ("x", "x@sub.company.co.test"), ("Zoe", "zoe+git@uni.test"), ("Claude", "noreply@anthropic.com"), ("x", ""),
                    ("rootine", "rootine@company.test"), ("x", "me@notbuilt-simple.ai"), ("x", "me@built-simple.ai.company.test"), ("x", "x@localhost.company.test"), ("x", "a@8.8.8.8")):
            for m in ("plain", "x\n\nCo-authored-by: A B <ab@company.test>\nSigned-off-by: Pat <pat.doe@mail.test>", "thanks to pat.doe@mail.test.",
                      "bump actions/checkout@v4 to actions/checkout@e69aff1, node@20, tool@1.2.3, 8.8.8.8 and version 10.4.2"):
                self.c(m, who, who)
        rc, o = self.run_it()
        self.assertEqual(rc, 0, o)
        for private in ("mail.test", "company", "uni.test", "doe"):
            self.assertNotIn(private, o)
        self.c("x\n\nfrom pat.doe@mail.test on root@box.test", ("Pat", "pat.doe@mail.test"), US)
        rc, o = self.run_it()
        self.assertEqual(rc, 1)
        self.assertNotIn("mail.test", o)

    def test_what_is_ours_to_leak_is_refused_as_author_or_committer(self):
        for who in (("root", "root@box.example.test"), ("x", "ROOT@company.test"), ("x", "a@built-simple.ai"), ("x", "a@Host.Built-Simple.AI"), ("x", "a@host.built-simple.ai."), ("x", "a@localhost"), ("x", "a@box"),
                    ("x", "a@box.local"), ("x", "a@box.LAN"), ("x", "a@box.localdomain"), ("x", "a@box.example.ts.net"), ("x", "a@192.168.0.9"), ("x", "a@[10.0.0.4]"), ("x", "a@100.100.1.2"),
                    ("x", "a@[fd00::1]"), ("Built-Simple", "me@company.test"), ("Built-Simple", "info@built-simple.ai.evil.test"), ("built-simple", "info@built-simple.ai"), ("root", "info@built-simple.ai"),
                    ("Built-Simple", "Info@built-simple.ai"), ("Built-Simple", ""), ("root", ""), ("Built-Simple", "12+Built-Simple@users.noreply.github.com"), ("Built-Simple", "noreply@github.com")):
            for k in ("author", "committer"):
                head = self.g("rev-parse", "HEAD").strip()
                self.c("x", **({"a": who} if k == "author" else {"c": who}))
                rc, o = self.run_it()
                self.assertEqual(rc, 1, (who, k, o))
                self.assertIn(k, o)
                self.g("reset", "-q", "--soft", head)

    def test_githubs_identity_for_us_only_when_github_made_the_merge(self):
        self.c("x", ("Built-Simple", "12+someone@users.noreply.github.com"), ("GitHub", "noreply@github.com"))
        self.assertEqual(self.run_it()[0], 1)

    def test_what_is_ours_to_leak_anywhere_in_a_message_is_refused(self):
        for m in ("x\n\nCo-authored-by: root <root@Box.example.test>", "x\n\nco-AUTHORED-by: a <a@box>", "x\n\nSigned-off-by: root", "x\n\n  Reviewed-by: a <a@x.built-simple.ai>",
                  "x\n\nCo-authored-by: a <a@box.local> <noreply@anthropic.com>", "from root@company.test in the middle\n\nof it", "ran on 192.168.0.9.", "ran on 10.0.0.4:8080", "at (172.16.3.9)",
                  "x\n\nCo-authored-by: root <root@box.test>\n\nmore text after it", "root@box in the title", "write to sales@built-simple.ai", "see `me@box.lan`", "me@192.168.0.2", "100.64.0.9 is up"):
            head = self.g("rev-parse", "HEAD").strip()
            self.c(m)
            rc, o = self.run_it()
            self.assertEqual(rc, 1, (m, o))
            self.g("reset", "-q", "--soft", head)

    def test_an_old_commit_deep_in_the_history_is_found(self):
        self.c("bad", ("root", "root@box.test"))
        for i in range(5):
            self.c("ok %d" % i)
        self.assertEqual(self.run_it()[0], 1)
        self.assertEqual(self.run_it("HEAD~3..HEAD")[0], 0)

    def test_another_branch_is_seen_with_all(self):
        self.g("checkout", "-q", "-b", "old")
        self.c("bad", ("root", "root@box.test"))
        self.g("checkout", "-q", "main")
        self.assertEqual(self.run_it()[0], 0)
        self.assertEqual(self.run_it("--all")[0], 1)

    def test_a_mailmap_or_a_replaced_commit_hides_nothing(self):
        self.c("bad", ("root", "root@box.test"))
        with open(os.path.join(self.d, ".mailmap"), "w") as fh:
            fh.write("Built-Simple <info@built-simple.ai> <root@box.test>\n")
        self.g("config", "log.mailmap", "true")
        self.assertEqual(self.run_it()[0], 1)
        self.g("replace", "HEAD", "HEAD~1")
        self.assertEqual(self.run_it()[0], 1)

    def test_a_tag_is_checked_too(self):
        e = {"GIT_COMMITTER_NAME": "root", "GIT_COMMITTER_EMAIL": "root@box.test"}
        self.g("tag", "-a", "v1.0.0", "-m", "x", env=e)
        rc, o = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("tagger", o)
        self.g("tag", "-d", "v1.0.0")
        self.g("tag", "-a", "v1.0.0", "-m", "x\n\nby root@box.test", env={"GIT_COMMITTER_NAME": US[0], "GIT_COMMITTER_EMAIL": US[1]})
        self.assertEqual(self.run_it()[0], 1)

    def test_nothing_to_check_or_unreadable_is_never_a_pass(self):
        self.assertEqual(self.run_it("HEAD..HEAD")[0], 1)
        self.assertEqual(self.run_it("no-such-thing")[0], 2)
        self.assertEqual(self.run_it("--max-count=0")[0], 2)
        self.assertEqual(self.run_it("--git-dir", os.path.join(self.d, "nope"))[0], 2)

    def test_the_address_itself_is_not_printed(self):
        self.c("x", ("root", "root@a-long-private-machine-name.example.test"))
        self.assertNotIn("private-machine", self.run_it()[1])

    def test_ci_runs_it_on_our_repo_over_the_whole_history(self):
        with open(os.path.join(ROOT, ".github", "workflows", "tests.yml")) as fh:
            t = fh.read()
        self.assertIn("tools/check-history", t)
        self.assertIn("fetch-depth: 0", t)
        self.assertIn("github.repository == 'Built-Simple/ai-os'", t)


if __name__ == "__main__":
    unittest.main()
