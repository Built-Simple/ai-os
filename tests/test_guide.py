"""Tests for the guide (guide/) and its bookkeeper (tools/guide). Stand-ins for gh, bw and claude; no network. Run: tools/run-tests"""
import importlib.machinery
import importlib.util
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "guide")
sys.dont_write_bytecode = True
_l = importlib.machinery.SourceFileLoader("guide_tool", TOOL)
G = importlib.util.module_from_spec(importlib.util.spec_from_loader("guide_tool", _l))
_l.exec_module(G)
PARTS = ["What you'll have", "You", "Your agent", "Check", "What broke for us"]
VAULT = {"serverUrl": None, "userEmail": "pat@example.test", "status": "locked"}

FAKE = '''#!/bin/sh
S="%s"
# a company GitHub, signed in too: GH_HOST decides which one gh talks to
if [ "%s" = gh ] && [ -n "$GH_HOST" ] && [ "$GH_HOST" != github.com ]; then
  echo "$GH_HOST: $*" >> "$S/wrong_host"
  case "$*" in "api user"*) printf '999\tcompany-me\n'; exit 0 ;; "repo view"*) echo PRIVATE; exit 0 ;; esac
fi
case "%s $*" in
  "gh --version"|"bw --version"|"claude --version") [ ! -e "$S/no_%s" ] && echo 1.2.3 ;;
  "gh api user"*) cat "$S/gh_user" 2>/dev/null ;;
  "gh auth status"*) [ -s "$S/gh_user" ] ;;
  "gh repo view"*isPrivate*) if grep -qx PRIVATE "$S/vis" 2>/dev/null; then echo true; else echo false; fi ;;
  "gh repo view"*) cat "$S/vis" 2>/dev/null ;;
  "bw status") cat "$S/bw_status" 2>/dev/null ;;
  "bw get password aios-guide-test") [ "$BW_SESSION" = good ] && cat "$S/pw" 2>/dev/null ;;
  "claude auth status") cat "$S/claude" 2>/dev/null ;;
  *) exit 9 ;;
esac
'''


def lesson_text(l):
    with open(os.path.join(ROOT, "guide", l[2]), encoding="utf-8") as fh:
        return fh.read()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="aios-guide-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.s = os.path.join(self.tmp, "state")
        self.bin = os.path.join(self.tmp, "bin")
        self.home = os.path.join(self.tmp, "home")
        for d in (self.s, self.bin, self.home):
            os.makedirs(d)
        for n in ("gh", "bw", "claude"):
            with open(os.path.join(self.bin, n), "w") as fh:
                fh.write(FAKE % (self.s, n, n, n))
            os.chmod(os.path.join(self.bin, n), 0o755)
        self.put("gh_user", "42\tpat\n")
        self.put("vis", "PRIVATE\n")
        self.put("bw_status", json.dumps(VAULT))
        self.put("pw", "S3CRET-value-123\n")
        self.put("claude", '{"loggedIn": true}')
        with open(os.path.join(self.bin, "pgrep"), "w") as fh:        # a running remote control session is the file "rc"
            fh.write('#!/bin/sh\necho "$*" >> "%s/pgrep_args"\n[ -e "%s/rc" ] && { echo 4242; exit 0; }\nexit 1\n' % (self.s, self.s))
        os.chmod(os.path.join(self.bin, "pgrep"), 0o755)
        with open(os.path.join(self.bin, "ps"), "w") as fh:            # what process 4242 is: claude itself
            fh.write('#!/bin/sh\ncase "$*" in *"args= -p 4242"*) echo "claude remote-control --name desk" ;; *) exit 1 ;; esac\n')
        os.chmod(os.path.join(self.bin, "ps"), 0o755)
        self.env = {"PATH": self.bin + ":/usr/local/bin:/usr/bin:/bin", "HOME": self.home, "LC_ALL": "C",
                    "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.test",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.test", "PYTHONDONTWRITEBYTECODE": "1"}
        self.repo = os.path.join(self.tmp, "my repo")
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__", "local", "tool-library", "recipes"))
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-qm", "Initial commit")
        bare = os.path.join(self.tmp, "up.git")
        subprocess.check_call(["git", "init", "-q", "--bare", bare], env=self.env)
        self.git("remote", "add", "origin", "https://github.com/pat/my-ai-os.git")
        self.bare = bare
        self.push()

    def put(self, n, text):
        with open(os.path.join(self.s, n), "w") as fh:
            fh.write(text)

    def git(self, *a):
        return subprocess.run(["git"] + list(a), cwd=self.repo, env=self.env, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT).stdout.decode()

    def push(self):
        self.git("push", "-q", self.bare, "HEAD:main")        # what a push to origin would do; there is no network
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("config", "branch.main.remote", "origin")
        self.git("config", "branch.main.merge", "refs/heads/main")
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")

    def write(self, rel, text):
        p = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(text)

    def read(self, rel):
        try:
            with open(os.path.join(self.repo, rel)) as fh:
                return fh.read()
        except OSError:
            return ""

    def save(self, files):
        for k, v in files.items():
            self.write(k, v)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.push()

    def g(self, *a, **kw):
        env = dict(self.env, **kw.get("env", {}))
        p = subprocess.run([sys.executable, "tools/guide"] + list(a), cwd=self.repo, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        return p.returncode, p.stdout.decode()

    def tty(self, kind, answer, first=b"", before_answer=None, stdin=None):
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.repo)
            if stdin:
                os.dup2(os.open(stdin, os.O_RDONLY), 0)
            os.execve(sys.executable, [sys.executable, "tools/guide", "account", kind], self.env)
        if first:
            os.write(fd, first)
        say = answer if isinstance(answer, list) else [lambda c: answer if answer is None else "%s %s" % (answer, c)]
        buf, n, at, end = b"", 0, 0, time.time() + 30
        while time.time() < end:
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    c = os.read(fd, 4096)
                except OSError:
                    break
                if not c:
                    break
                buf += c
                m = re.search(rb"this code: (\S+)\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
                if m:
                    at += m.end()
                    if first:                        # an early line has answered this one already: it's the last one shown that waits
                        more = re.search(rb"this code: \S+\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
                        if more or select.select([fd], [], [], 0.3)[0]:
                            if not more:
                                continue
                            m = re.search(rb"this code: (\S+)\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
                            at += m.end()
                    if n == 0 and before_answer:
                        before_answer()
                    a = say[n](m.group(1).decode()) if n < len(say) else ""
                    n += 1
                    os.write(fd, b"\x04" if a is None else a.encode() + b"\n")
        _, st = os.waitpid(pid, 0)
        os.close(fd)
        return os.WEXITSTATUS(st), buf.decode()

    def passed(self):
        return [m.group(1) for m in map(G.ROW.match, self.read(G.PROGRESS).splitlines()) if m and m.group(2) == "passed"]

    MEM = "---\nname: %s\ndescription: d\nmetadata:\n  type: user\n---\n\nSource: imported chat export 2027-01-01\n"

    def arrange(self, lid):
        """Do what the lesson asks, the way a person and their agent would."""
        deny = self.read("guide/deny-rules.json")
        if lid == "0.1":
            self.save({"notes/what-i-want.md": "# Want\nI want it to sort my mail every day. I want a plan each morning.\n"})
        elif lid == "0.3":
            self.save({"config/profile.toml": "# choices\nharness = \"claude\"\nreason = \"it is what I have already\"\n"})
            self.g("branch", "D", "wants help with the mail")
        elif lid == "1.2":
            self.save({"CLAUDE.md": "# Rules\n" + "Work for Pat and ask before spending money. " * 8})
        elif lid == "1.3":
            self.save({".claude/settings.json": deny})
        elif lid == "1.4":
            self.save({"docs/needs-owner.md": self.read("docs/needs-owner.md") +
                       "| 3 | Refused: reading local/deny-test/.env | none, exercise | refused | 2027-01-01 | done |\n"})
        elif lid == "2.1":
            self.assertEqual(self.tty("github", "pat")[0], 0)
        elif lid == "2.3" or lid == "2.4":
            f = {"memory/m%d.md" % i: self.MEM % ("m%d" % i) for i in range(3)}
            f["memory/MEMORY.md"] = "".join("- [M](m%d.md) - x\n" % i for i in range(3))
            if lid == "2.4":
                f["todo/goals.md"] = "# Goals\n1. Mine\n"
                f["docs/live-facts.md"] = "# Live facts\n| a | b | c | me | 2027-02-02 |\n"
            self.save(f)
        elif lid == "2.5":
            self.save({"notes/looked-first.md": "Looking for: a backup tool\nSearched: tools, docs, git log\n"
                       "Found: nothing at all in there\nSo I will: build a small one\n"})
        elif lid == "3.1":
            self.assertEqual(self.tty("vault", "pat@example.test")[0], 0)
        elif lid == "3.3":
            self.save({"docs/incidents/2027-01-01-leak-drill.md": "# Drill\n" + "".join(
                "\n## %s\n\nSomething honest here.\n" % h for h in ("What leaked", "Who was told", "Saved first", "Changed at the service", "Still in history"))})
        elif lid.startswith("4."):
            self.arrange4(lid)

    TREE = "0123456789abcdef0123456789abcdef01234567"
    MATCHED = "Matched: tree %s = %s" % (TREE, TREE)
    RC_ROW = "| Remote control | session my-desk answers from my phone | open the Claude app, pick my-desk | me | %s |\n"
    DRILL = "# Restore drill %s\n\n## Backed up to\n\nmy private GitHub repo\n\n## Restored into\n\nan empty temporary folder\n\n" \
            "## Compared\n\nthe tree id of HEAD in both\n\n## Result\n\n%s\n\n## Not in this backup\n\nlocal/ and the vault, on purpose\n"

    def arrange4(self, lid):
        if lid == "4.1":
            self.put("rc", "")
            self.save({"docs/live-facts.md": self.read("docs/live-facts.md") + self.RC_ROW % G.today()})
        elif lid == "4.2":
            self.save({"notes/after-reboot.md": "## Comes back by itself\n\nmy files and the remote control service\n\n"
                       "## Needs me\n\nunlocking the vault in my own terminal\n\n## Tested\n\n%s: restarted, all as listed\n" % G.today()})
        elif lid == "4.3":
            self.git("tag", "before-practice-" + G.today())
            self.write("practice.md", "a harmless change\n")        # only this file: the undo must not take guide/progress.md back too
            self.git("add", "practice.md")
            self.git("commit", "-qm", "practice")
            self.git("revert", "--no-edit", "HEAD")
            self.push()
        elif lid == "4.4":
            self.save({"notes/restore-drill.md": self.DRILL % (G.today(), self.MATCHED + " A memory file reads.")})

    def inproc(self, lid, boot, run=None):
        """4.2 reads when the computer started, which no stand-in on PATH can change: run the tool in this process instead.
        run, when given, stands in for the tool's run() (to fake the processes 4.1 sees)."""
        from unittest import mock
        said, old, here = [], dict(os.environ), os.getcwd()
        os.environ.clear()
        os.environ.update(self.env)
        os.chdir(self.repo)
        try:
            with mock.patch.object(G, "boot_time", lambda: boot), mock.patch.object(G, "out", lambda t="": said.append(str(t))), \
                    mock.patch.object(G, "run", run or G.run):
                rc = G.main(["check", lid])
        finally:
            os.chdir(here)
            os.environ.clear()
            os.environ.update(old)
        return rc, "\n".join(said)

    def direct(self, fn):
        """Call one check function in this process, with the stand-ins on PATH."""
        old = dict(os.environ)
        os.environ.clear()
        os.environ.update(self.env)
        try:
            return fn(G.Repo(self.repo))
        finally:
            os.environ.clear()
            os.environ.update(old)

    def started_at_41(self):
        m = G.STARTED.search(self.read("guide/progress.md"))
        return int(m.group(1)) if m else None

    def passed_at_41(self):
        m = G.PASSED_AT.search(self.read("guide/progress.md"))
        return int(m.group(1)) if m else None

    def check(self, lid, boot="later"):
        """boot: when the computer started, in seconds; "later" is a second after the moment 4.1 passed (or, for an older
        row without that moment, a minute after the start 4.1 saw)."""
        if lid == "4.2":
            later = (self.passed_at_41() + 1) if self.passed_at_41() else (self.started_at_41() or 0) + 60
            return self.inproc(lid, later if boot == "later" else boot)
        return self.g("check", lid, env={"BW_SESSION": "good"} if lid == "3.2" else {})

    def through(self, last):
        for l in G.LESSONS:
            self.arrange(l[0])
            rc, o = self.check(l[0])
            self.assertEqual(rc, 0, (l[0], o))
            if l[0] == last:
                return


class Walk(Base):
    def test_every_check_fails_before_the_work_and_passes_after(self):
        already = {"0.2", "1.1", "2.2", "3.2"}       # these only look at what's installed or signed in; broken below
        for l in G.LESSONS:
            if l[0] not in already and l[0] not in ("2.3", "2.4"):
                rc, o = self.check(l[0])
                self.assertEqual(rc, 1, (l[0], o))
                self.assertIn("NOT PASSED", o)
                self.assertNotIn(l[0], self.passed())
            self.arrange(l[0])
            rc, o = self.check(l[0])
            self.assertEqual((rc, o.startswith("PASSED " + l[0])), (0, True), (l[0], o))
            self.assertIn(l[0], self.passed())
        rc, o = self.g("next")
        self.assertEqual(rc, 0, o)
        self.assertIn("You have finished the trunk (0.1 to 4.4)", o)
        self.assertIn("D, Email, calendar and mornings:  guide/branch-d-email-calendar-mornings.md", o)
        self.assertIn("have no check", o)
        self.assertNotIn("written yet", o)
        self.assertNotIn("branch-b-", o)

    def test_a_lesson_is_closed_until_the_ones_it_needs_have_passed(self):
        for l in G.LESSONS:
            if l[4]:
                self.arrange(l[0]) if l[0] in ("1.3", "1.4", "2.5", "3.3") else None
                rc, o = self.check(l[0])
                self.assertEqual(rc, 1, (l[0], o))
                self.assertIn("isn't open yet", o)
        self.assertEqual(self.passed(), [])

    def test_next_goes_in_order_and_starts_at_the_beginning(self):
        self.assertIn("lesson 0.1", self.g("next")[1])
        self.through("2.2")
        self.assertIn("lesson 0.3", self.g("next")[1])


class Refuses(Base):
    def test_a_hand_written_pass_is_taken_off(self):
        self.write(G.PROGRESS, "| 0.1 | passed | 2027-01-01 | trust me |\n| 1.3 | passed | 2027-01-01 | x |\n")
        rc, o = self.g("next")
        self.assertIn("No longer passed: 0.1", o)
        self.assertIn("lesson 0.1", o)
        self.assertEqual(self.passed(), [])

    def test_a_hand_written_pass_does_not_open_the_next_lesson(self):
        self.write(G.PROGRESS, "| 1.1 | passed | 2027-01-01 | x |\n| 2.1 | passed | 2027-01-01 | x |\n")
        rc, o = self.check("2.2")
        self.assertEqual(rc, 1)
        self.assertIn("no longer passes", o)

    def test_a_hand_written_skip_of_a_lesson_that_cannot_be_skipped_is_ignored(self):
        self.write(G.PROGRESS, "| 2.1 | skipped | 2027-01-01 | x |\n| 1.1 | passed | 2027-01-01 | x |\n")
        self.assertIn("isn't open yet", self.check("2.2")[1])

    def test_a_pass_goes_when_what_it_proved_goes(self):
        self.through("1.4")
        self.git("rm", "-q", ".claude/settings.json")
        self.git("commit", "-qm", "gone")
        self.push()
        rc, o = self.g("status")
        self.assertIn("No longer passed: 1.3", o)
        self.assertNotIn("1.4", self.passed())
        self.assertIn("1.2", self.passed())

    def test_a_check_that_fails_later_is_not_left_marked(self):
        self.through("0.1")
        self.git("rm", "-q", "notes/what-i-want.md")
        self.git("commit", "-qm", "gone")
        self.assertEqual(self.check("0.1")[0], 1)
        self.assertEqual(self.passed(), [])

    def test_a_check_that_crashes_is_not_a_pass(self):
        rep = G.Repo(self.repo)
        old = G.BY_ID["0.1"]
        G.BY_ID["0.1"] = old[:3] + ((lambda r: 1 / 0),) + old[4:]
        try:
            self.assertIn("broke", G.check_one(rep, "0.1"))
        finally:
            G.BY_ID["0.1"] = old

    def test_skip(self):
        for lid in G.NEVER_SKIP:
            self.assertEqual(self.g("skip", lid, "do not want it")[0], 1, lid)
        self.assertEqual(self.g("skip", "2.3", "")[0], 1)
        self.assertEqual(self.g("skip", "2.3", "no old chats")[0], 0)
        self.assertIn("skipped  2.3", self.g("status")[1])
        self.assertEqual(self.passed(), [])

    def test_unknown_lessons_and_words(self):
        for a in (["check", "9.9"], ["check"], ["pass", "1.1"], ["check", "1.1", "--force"], ["account", "bank"]):
            self.assertEqual(self.g(*a)[0], 1, a)

    def test_branches(self):
        for bad in (["B", "C", "D"], ["Z"], ["A"], ["B", "B"], []):
            self.assertEqual(self.g("branch", *(bad + ["a good enough reason"]))[0], 1, bad)
        self.assertEqual(self.g("branch", "B", "x")[0], 1)
        for bad in (["B", "C", "D"], []):
            with self.assertRaises(G.Stop):
                G.cmd_branch(G.Repo(self.repo), bad, "a good enough reason")
        rc, o = self.g("branch", "c", "F", "they make videos | and have a card")
        self.assertEqual(rc, 0, o)
        self.assertIn("Branch D comes first for that:  guide/branch-d-email-calendar-mornings.md", o)
        self.assertIn("guide/branch-c-run-a-channel.md", o)
        self.assertIn("guide/branch-f-customers.md", o)
        self.assertIn("have no check", o)
        self.assertNotIn("written yet", o)
        self.assertIn("Branches: C F | they make videos / and have a card", self.read(G.PROGRESS))
        self.through("0.1")
        self.assertIn("Branches: C F |", self.read(G.PROGRESS))


class Details(Base):
    def fails(self, lid, words):
        rc, o = self.check(lid)
        self.assertEqual(rc, 1, (lid, o))
        self.assertIn(words, o)
        self.assertNotIn(lid, self.passed())

    def test_uncommitted_work_does_not_pass(self):
        self.write("notes/what-i-want.md", "I want it to sort my mail every day. I want a plan each morning.\n")
        self.fails("0.1", "isn't saved in git")
        self.save({})
        self.assertEqual(self.check("0.1")[0], 0)
        self.write("notes/what-i-want.md", "I want it to do my taxes for me. I want it to be right.\n")
        self.fails("0.1", "isn't saved in git")
        self.git("rm", "-q", "--cached", "notes/what-i-want.md")
        self.git("commit", "-qm", "untracked again")
        self.write(".gitignore", self.read(".gitignore") + "notes/\n")
        self.fails("0.1", "isn't saved in git")

    def test_tools_missing_and_not_signed_in(self):
        self.put("no_claude", "")
        self.fails("0.2", "claude")
        self.fails("1.1", "isn't installed")
        os.unlink(os.path.join(self.s, "no_claude"))
        for bad in ('{"loggedIn": false}', '{"loggedIn": "true"}', "", "[]"):
            self.put("claude", bad)
            self.fails("1.1", "isn't signed in")

    def test_rules_with_blanks(self):
        self.through("2.2")
        self.save({"CLAUDE.md": "Work for <OWNER>. " + "x " * 200})
        self.fails("1.2", "1 blank")
        self.save({"CLAUDE.md": "short"})
        self.fails("1.2", "nearly empty")

    def test_deny_rules_missing_cancelled_or_unreadable(self):
        self.through("1.2")
        d = json.loads(self.read("guide/deny-rules.json"))
        for n in range(len(d["permissions"]["deny"])):
            less = d["permissions"]["deny"][:n] + d["permissions"]["deny"][n + 1:]
            self.write(".claude/settings.json", json.dumps({"permissions": {"deny": less}}))
            self.fails("1.3", "1 deny rule(s) are missing")
        self.save({".claude/settings.json": json.dumps({"permissions": {"deny": d["permissions"]["deny"] + ["Read(!.env)"]}})})
        self.fails("1.3", "cancels")
        for bad in ("{", "[]", '{"permissions": {"allow": []}}'):
            self.save({".claude/settings.json": bad})
            self.fails("1.3", "deny list")

    def test_the_example_rows_are_not_a_refusal_of_yours(self):
        self.through("1.3")
        self.fails("1.4", "no row of your own")

    def test_memories(self):
        self.through("1.4")
        self.save({"memory/a.md": "no shape", "memory/b.md": self.MEM % "b", "memory/c.md": self.MEM % "c"})
        self.fails("2.4", "doesn't start the way")
        self.save({"memory/a.md": self.MEM % "a"})
        self.fails("2.4", "no line in memory/MEMORY.md")
        self.save({"memory/MEMORY.md": "(a.md) (b.md) (c.md)"})
        self.fails("2.4", "todo/goals.md is still the example")

    def test_the_export_must_stay_out_of_git(self):
        self.through("1.4")
        self.arrange("2.3")
        self.save({"import/conversations.json": "[]"})
        self.fails("2.3", "the export itself is in git")

    def test_looked_first_and_drill_need_every_line(self):
        self.save({"notes/looked-first.md": "Looking for: a backup tool\nSearched: \nFound: nothing in there\nSo I will: build it\n"})
        self.assertIn("Searched:", G.c25(G.Repo(self.repo)))
        self.save({"docs/incidents/2027-01-01-leak-drill.md": "## What leaked\n\n## Who was told\n\nthe owner, at once\n"})
        self.assertIn("What leaked", G.c33(G.Repo(self.repo)))


class Accounts(Base):
    def conf(self):
        return json.loads(self.read(G.CONFIRMED) or "{}")

    def test_it_shows_the_account_asks_and_only_the_name_and_this_code_are_a_yes(self):
        for kind, good in (("github", "pat"), ("vault", "pat@example.test")):
            for bad in (lambda c: "", lambda c: "yes", lambda c: good, lambda c: c, lambda c: good + c, lambda c: good + "  " + c, lambda c: " " + good + " " + c,
                        lambda c: good.upper() + " " + c, lambda c: good + " " + c + " ", lambda c: good + " x " + c, lambda c: good + " " + c[:3], lambda c: good + " ????",
                        lambda c: good + "x " + c, lambda c: " " + c, lambda c: None):
                rc, o = self.tty(kind, [bad] * 3)
                self.assertNotEqual(rc, 0, (kind, o))
                self.assertIn(good, o)
                self.assertNotIn(kind, self.conf())
                self.assertIn("STOPPED", o + ("STOPPED" if bad("AAAA") is None else ""))
                self.assertEqual(len(re.findall("this code: ", o)), 1 if bad("AAAA") is None else 3)
                if bad("AAAA") is not None:
                    self.assertIn("logout", o)
            for before in (0, 1, 2):
                for say in (lambda c: good + " " + c, lambda c: good + " " + c.lower()):
                    rc, o = self.tty(kind, [lambda c: ""] * before + [say])
                    self.assertEqual(rc, 0, o)
                    self.assertIn(kind, self.conf())
                    self.tty(kind, [lambda c: "no"] * 3)
                    self.assertNotIn(kind, self.conf())

    def test_the_pages_and_the_question_say_what_to_type(self):
        for f in ("2.1-the-right-github-account.md", "3.1-the-right-vault.md"):
            with open(os.path.join(ROOT, "guide", f)) as fh:
                t = fh.read()
            self.assertIn("Press Enter three times", t, f)
            self.assertIn("a space and the code", t, f)
            for old in ("types the name,", "Press Enter. It stops", "only the name typed there", "unless you type its name.", "Type the email. "):
                self.assertNotIn(old, t, f)
        self.assertIn("To say yes type that name, a space, and this code: ", self.tty("github", [lambda c: "no"] * 3)[1])
        self.assertIn("To say yes type pat@example.test, a space, and this code: ", self.tty("vault", [lambda c: "no"] * 3)[1].replace("type that name", "type pat@example.test"))

    def test_an_old_code_is_no_good_for_a_new_question_and_codes_have_no_look_alikes(self):
        seen = []
        rc, o = self.tty("github", [lambda c: (seen.append(c), "pat " + (seen[0] if len(seen) > 1 else "ZZZZ9"))[1]] * 3)
        self.assertEqual((rc, self.conf(), len(set(seen))), (1, {}, 3), o)
        many = [G.new_code() for _ in range(2000)]
        self.assertEqual(set("".join(many)), set("ABCDEFGHJKMNPQRSTUVWXYZ23456789"))
        self.assertEqual({len(c) for c in many}, {4})
        self.assertGreater(len(set(many)), 1980)

    def test_no_random_numbers_no_question(self):
        from unittest import mock
        for e in (OSError("x"), NotImplementedError("x")):
            with mock.patch.object(G.secrets, "choice", side_effect=e), mock.patch.object(G, "ask_tty", side_effect=AssertionError("it asked")):
                with self.assertRaises(G.Stop) as c:
                    G.ask_yes("GitHub account", "pat", "pat")
                self.assertIn("can't make a code", str(c.exception))

    def test_the_code_is_on_the_terminal_and_not_in_the_note_or_the_output(self):
        from unittest import mock
        asked, said = [], []
        with mock.patch.object(G, "ask_tty", lambda p: (asked.append(p), "pat " + p.rsplit("this code: ", 1)[1][:4])[1]), mock.patch.object(G, "out", lambda t="": said.append(str(t))):
            self.assertIs(G.ask_yes("GitHub account", "pat", "pat"), True)
        code = asked[0].rsplit("this code: ", 1)[1][:4]
        self.assertNotIn(code, "".join(said))
        rc, o = self.tty("github", "pat")
        self.assertNotIn(re.search(r"this code: (\S+)", o).group(1), self.read(G.CONFIRMED))
        with open(os.path.join(ROOT, "tools", "guide")) as fh:
            self.assertNotIn("termios", fh.read())

    def test_input_that_does_not_stop_is_three_wrong_answers(self):
        for unit in (b"pat\n", b"\n", b"pat ABCD\n"):
            pid, fd = pty.fork()
            if pid == 0:
                os.chdir(self.repo)
                os.execve(sys.executable, [sys.executable, "tools/guide", "account", "github"], self.env)
            os.set_blocking(fd, False)
            buf, end, st = b"", time.time() + 25, None
            while time.time() < end and st is None:
                for f in (lambda: os.write(fd, unit * 50), lambda: os.read(fd, 65536)):
                    try:
                        x = f()
                        buf += x if isinstance(x, bytes) else b""
                    except OSError:
                        time.sleep(0.002)
                p, x = os.waitpid(pid, os.WNOHANG)
                st = x if p else None
            if st is None:
                os.kill(pid, 9)
                os.waitpid(pid, 0)
            os.close(fd)
            self.assertEqual((st, self.conf()), (256, {}), buf[-300:])

    def test_a_company_github_in_gh_host_is_never_the_one_asked_about_or_checked(self):
        self.env["GH_HOST"] = "ghe.company.test"
        rc, o = self.tty("github", "pat")
        self.assertEqual(rc, 0, o)
        self.assertNotIn("company-me", o)
        for lid in ("1.1", "2.1", "2.2"):
            rc, o = self.check(lid)
            self.assertEqual(rc, 0, (lid, o))
        self.put("vis", "PUBLIC\n")
        self.assertIn("doesn't say this repo is private", self.check("2.2")[1])
        self.assertFalse(os.path.exists(os.path.join(self.s, "wrong_host")))

    def test_every_sign_in_command_names_github_and_a_token_is_named_not_shown(self):
        for names in ((), ("GH_TOKEN",), ("GITHUB_TOKEN",), ("GH_TOKEN", "GITHUB_TOKEN")):
            for n in ("GH_TOKEN", "GITHUB_TOKEN"):
                self.env.pop(n, None)
            for n in names:
                self.env[n] = "TOKENVALUE-do-not-print"
            self.put("gh_user", "42\tpat\n")
            outs = [self.tty("github", [lambda c: "no"] * 3)[1]]
            self.assertEqual(self.tty("github", "pat")[0], 0)
            self.put("gh_user", "43\teve\n")
            outs += [self.check("2.1")[1] if self.check("1.1")[0] == 0 else ""]
            self.put("gh_user", "")
            outs += [self.tty("github", "pat")[1]]
            for o in outs:
                self.assertNotIn("TOKENVALUE", o)
                for n in ("GH_TOKEN", "GITHUB_TOKEN"):
                    self.assertEqual(n + " is set" in o, n in names, (names, o))
                found = re.findall(r"gh auth (?:login|logout|status)[^\n]*", o)
                self.assertTrue(found, o)
                for f in found:
                    self.assertIn("--hostname github.com", f)
            self.assertNotIn("is set", self.tty("vault", [lambda c: "no"] * 3)[1])

    def test_without_a_terminal_nobody_can_say_yes(self):
        p = subprocess.run([sys.executable, "tools/guide", "account", "github"], cwd=self.repo, env=self.env, input=b"pat\npat\n",
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn(b"no terminal", p.stdout)
        self.assertEqual(self.conf(), {})

    def test_an_answer_typed_before_the_question_does_not_count(self):
        for first in (b"pat\npat\npat\n", b"pat AAAA\n" * 3, b"pat\n" * 900, b"\n" * 4000):
            rc, o = self.tty("github", [lambda c: "no"] * 3, first=first)
            self.assertEqual(rc, 1, o)
            self.assertEqual(self.conf(), {})
        self.assertEqual(self.tty("github", "pat", stdin=os.devnull)[0], 0)        # the terminal, whatever stdin is
        self.assertEqual(self.tty("github", "pat", first=b"\n")[0], 0)        # one early Enter is one try

    def test_a_no_takes_back_an_earlier_yes(self):
        self.tty("github", "pat")
        self.tty("github", [lambda c: "no"] * 3)
        self.assertEqual(self.conf(), {})

    def test_the_account_changing_while_it_asks_is_not_a_yes(self):
        rc, o = self.tty("github", "pat", before_answer=lambda: self.put("gh_user", "43\tpat\n"))
        self.assertEqual(rc, 1, o)
        self.assertEqual(self.conf(), {})

    def test_a_different_github_account_later_stops(self):
        self.through("2.2")
        for other in ("7\tsomeoneelse\n", "7\tpat\n", "42\tpat2\n"):
            self.put("gh_user", other)
            for lid in ("2.1", "2.2"):
                self.assertEqual(self.check(lid)[0], 1, (other, lid))
            self.assertIn("DIFFERENT", G_out(self, "2.1"))

    def test_a_different_vault_or_server_stops_and_nothing_is_fetched(self):
        self.through("3.1")
        for change in ({"userEmail": "other@example.test"}, {"serverUrl": "https://vault.example.test"}, {"status": "unauthenticated"}, {"userEmail": None}):
            self.put("bw_status", json.dumps(dict(VAULT, **change)))
            self.put("pw", "S3CRET-value-123\n")
            rc, o = self.check("3.2")
            self.assertEqual(rc, 1, (change, o))
            self.assertIn("DIFFERENT" if "userEmail" in change and change["userEmail"] or "serverUrl" in change else "didn't say", o)
            self.put("bw_status", json.dumps(VAULT))
            self.assertEqual(self.check("3.1")[0], 0)
            self.assertEqual(self.check("3.2")[0], 0)

    def test_odd_answers_from_gh_are_not_an_account(self):
        for bad in ("", "pat\n", "42\tpa t\n", "x\tpat\n", "42\tpat\nextra\n", "42\t-pat\n"):
            self.put("gh_user", bad)
            rc, o = self.tty("github", "pat")
            self.assertEqual(rc, 1, bad)
            self.assertEqual(self.conf(), {})

    def test_the_vault_email_is_not_written_down_and_the_note_is_private(self):
        self.tty("vault", "pat@example.test")
        self.assertNotIn("pat@example", self.read(G.CONFIRMED))
        self.assertEqual(os.stat(os.path.join(self.repo, G.CONFIRMED)).st_mode & 0o777, 0o600)
        self.assertEqual(self.git("status", "--porcelain").strip(), "")

    def test_no_note_is_made_where_git_would_see_it(self):
        self.save({".gitignore": "*.pyc\n"})
        rc, o = self.tty("github", "pat")
        self.assertEqual(rc, 1)
        self.assertIn("must be ignored", o)

    def test_repo_must_be_theirs_private_pushed_and_local_untracked(self):
        self.through("2.1")
        for vis in ("PUBLIC\n", "INTERNAL\n", "", "private\n"):
            self.put("vis", vis)
            self.assertIn("doesn't say this repo is private", G_out(self, "2.2"))
        self.put("vis", "PRIVATE\n")
        for url in ("https://github.com/other/x.git", "https://evil.test/pat/x.git", "https://github.com.evil.test/pat/x", "/tmp/pat/x"):
            self.git("config", "remote.origin.url", url)
            rc, o = self.check("2.2")
            self.assertEqual(rc, 1, url)
            self.assertIn("belongs to other" if "/other/" in url else "no GitHub copy called origin", o)
        self.git("config", "remote.origin.url", "git@github.com:pat/my-ai-os.git")
        self.assertEqual(self.check("2.2")[0], 0)
        self.write("x.md", "x")
        self.git("add", "x.md")
        self.git("commit", "-qm", "x")
        self.assertIn("aren't on GitHub", G_out(self, "2.2"))
        self.push()
        self.write("local/seen.txt", "x")
        self.git("add", "-f", "local/seen.txt")
        self.git("commit", "-qm", "x")
        self.push()
        self.assertIn("local/ are tracked", G_out(self, "2.2"))

    ELSEWHERE = [("config", "remote.origin.pushurl", "https://ghe.company.test/pat/my-ai-os.git"), ("config", "remote.origin.pushurl", "https://github.com/someone/else.git"),
        ("config", "remote.origin.pushurl", "https://github.com/pat/my-ai-os-2.git"), ("config", "remote.origin.pushurl", "/srv/x.git"), ("config", "remote.origin.pushurl", "https://github.com.evil.test/pat/my-ai-os"),
        ("config", "--add", "remote.origin.url", "https://github.com/someone/else.git"), ("config", "url.https://evil.test/.pushInsteadOf", "https://github.com/"),
        ("config", "remote.pushDefault", "other"), ("config", "branch.main.pushRemote", "other"), ("config", "branch.main.pushRemote", "https://github.com/someone/else.git"), ("config", "branch.main.remote", "other")]

    def test_a_repo_that_pushes_somewhere_else_does_not_pass(self):
        self.through("2.2")
        self.git("remote", "add", "other", "https://github.com/someone/else.git")
        self.assertEqual(self.check("2.2")[0], 0)
        clean = self.read(".git/config")
        for c in self.ELSEWHERE:
            self.write(".git/config", clean)
            self.git(*c)
            rc, o = self.check("2.2")
            self.assertEqual(rc, 1, c)
            self.assertIn("origin pushes somewhere else", o, c)
        self.write(".git/config", clean)
        self.git("config", "branch.main.pushRemote", "origin")
        self.git("config", "remote.pushDefault", "other")
        self.assertEqual(self.check("2.2")[0], 0)
        self.git("config", "branch.main.remote", "other")
        self.assertIn("origin pushes somewhere else", self.check("2.2")[1])
        for c in (("config", "remote.origin.pushurl", "git@github.com:pat/my-ai-os.git"), ("config", "remote.origin.pushurl", "https://github.com/Pat/My-AI-OS"), ("config", "branch.main.pushRemote", "origin")):
            self.write(".git/config", clean)
            self.git(*c)
            self.assertEqual(self.check("2.2")[0], 0, c)

    def test_the_password_is_never_printed_or_written(self):
        self.through("3.1")
        rc, o = self.g("check", "3.2")
        self.assertIn("vault is locked here", o)
        rc, o = self.check("3.2")
        self.assertEqual(rc, 0, o)
        self.assertNotIn("S3CRET", o)
        for base, _, files in os.walk(self.repo):
            for f in files:
                with open(os.path.join(base, f), "rb") as fh:
                    self.assertNotIn(b"S3CRET", fh.read(), f) if f != "test_guide.py" else None
        self.put("pw", "short\n")
        self.assertEqual(self.check("3.2")[0], 1)

    def test_no_password_is_fetched_for_an_unconfirmed_vault(self):
        os.unlink(os.path.join(self.s, "pw"))
        with open(os.path.join(self.bin, "bw"), "a") as fh:
            fh.write('case "$1" in get) touch "%s/fetched" ;; esac\n' % self.s)
        os.environ["BW_SESSION"] = "good"
        old = os.environ["PATH"]
        os.environ["PATH"] = self.env["PATH"]
        try:
            self.assertIn("nobody has said yet", G.c32(G.Repo(self.repo)))
        finally:
            os.environ["PATH"] = old
            del os.environ["BW_SESSION"]
        self.assertFalse(os.path.exists(os.path.join(self.s, "fetched")))


def G_out(t, lid):
    return t.check(lid)[1]


class Pages(unittest.TestCase):
    def test_every_lesson_has_the_five_parts_in_order_and_they_are_not_empty(self):
        for l in G.LESSONS:
            t = lesson_text(l)
            heads = re.findall(r"^## (.+)$", re.sub(r"```.*?```", "", t, flags=re.S), re.M)
            self.assertEqual(heads, PARTS, l[0])
            for body in re.split(r"^## .+$", re.sub(r"^(## (?!%s$))" % "$|".join(PARTS), r" \1", t, flags=re.M), flags=re.M)[1:]:
                self.assertGreater(len(body.strip()), 25, l[0])
            self.assertTrue(t.startswith("# %s " % l[0]), l[0])

    def test_each_page_opens_with_its_title_and_a_two_sentence_answer(self):
        for l in G.LESSONS:
            t = lesson_text(l).split("\n")
            self.assertEqual(t[0], "# %s %s" % (l[0], l[1]))
            self.assertEqual(len(re.findall(r"[.!?](?:\s|$)", re.sub(r"\S+\.\S+", "x", t[2] + " ").replace("x ", "x. ", 0))) >= 1, True, l[0])
            self.assertTrue(60 < len(t[2]) < 420 and t[3] == "", l[0])
            self.assertNotIn("AI OS", l[1])

    def test_human_steps_are_counted_right(self):
        for l in G.LESSONS:
            you = lesson_text(l).split("\n## You\n")[1].split("\n## Your agent")[0]
            n = int(re.search(r"\*\*(\d+) steps?\.\*\*", you).group(1))
            self.assertEqual(n, len(re.findall(r"^\d+\. ", you, re.M)), l[0])

    def test_each_lesson_names_its_own_check_command(self):
        for l in G.LESSONS:
            self.assertIn("python3 tools/guide check %s\n" % l[0], lesson_text(l))

    def test_what_broke_is_dated_or_says_there_is_nothing(self):
        for l in G.LESSONS:
            b = lesson_text(l).split("## What broke for us")[1]
            self.assertTrue(re.search(r"\*\*(2026-\d\d-\d\d|November 2026)\.\*\*", b) or "Nothing to report yet" in b, l[0])

    def test_the_contents_page_lists_exactly_the_lessons_and_branches(self):
        with open(os.path.join(ROOT, "guide", "README.md"), encoding="utf-8") as fh:
            t = fh.read()
        want = [(l[0], l[1], l[2], ", ".join(l[4]) or "nothing") for l in G.LESSONS]
        self.assertEqual(re.findall(r"^\| (\d\.\d) \| \[(.+?)\]\((.+?)\) \| (.+?) \|$", t, re.M), want)
        self.assertEqual(re.findall(r"^\| ([A-Z]) \| \[(.+?)\]\((.+?)\) \| ", t, re.M), [(k, v[0], v[2]) for k, v in G.BRANCHES.items()])
        files = sorted(f for f in os.listdir(os.path.join(ROOT, "guide")) if re.match(r"\d", f))
        self.assertEqual(files, sorted(l[2] for l in G.LESSONS))
        self.assertEqual(sorted(f for f in os.listdir(os.path.join(ROOT, "guide")) if f.startswith("branch-")), sorted(v[2] for v in G.BRANCHES.values()))
        for w in ("not written yet", "none is written yet", "aren't written yet"):
            self.assertNotIn(w, t.lower())
        self.assertIn("not gated by a check", " ".join(t.split()))

    def test_each_branch_page_has_its_title_and_the_lesson_shape(self):
        for k, v in G.BRANCHES.items():
            with open(os.path.join(ROOT, "guide", v[2]), encoding="utf-8") as fh:
                t = fh.read()
            self.assertTrue(t.startswith("# Branch %s: %s\n" % (k, v[0])), k)
            for w in ("\nNeeds first: ", "**If you only read one thing:**", "no `tools/guide` check"):
                self.assertIn(w, t, k)
            lessons = re.split(r"^## ", t, flags=re.M)[1:]
            self.assertTrue(lessons, k)
            for n, body in enumerate(lessons, 1):
                self.assertTrue(body.startswith("%s%d " % (k, n)), (k, body[:20]))
                for part in ("**You:**", "**Your agent:**", "**How you know it works:**", "**What we learned:**"):
                    self.assertIn(part, body, (k, n, part))
                self.assertTrue(140 <= len(body.split()) <= 360, (k, n, len(body.split())))

    def test_guide_and_intake_pages_are_plain_ascii(self):
        names = ["guide/" + f for f in os.listdir(os.path.join(ROOT, "guide")) if f.endswith(".md")] + ["setup/intake.md", "README.md", "tools/guide"]
        for n in names:
            with open(os.path.join(ROOT, n), "rb") as fh:
                b = fh.read()
            self.assertEqual([(i, c) for i, c in enumerate(b) if c > 127][:1], [], n)

    def test_every_need_comes_earlier_so_the_order_can_be_walked(self):
        seen = set()
        for l in G.LESSONS:
            self.assertTrue(set(l[4]) <= seen, l[0])
            seen.add(l[0])

    def test_links_and_named_files_exist(self):
        names = ["guide/" + f for f in os.listdir(os.path.join(ROOT, "guide")) if f.endswith(".md")] + ["setup/intake.md"]
        for n in names:
            with open(os.path.join(ROOT, n), encoding="utf-8") as fh:
                t = fh.read()
            for link in re.findall(r"\]\(([^)#]+)\)", t):
                if "://" not in link:
                    self.assertTrue(os.path.exists(os.path.join(ROOT, os.path.dirname(n), link)), (n, link))
            for f in re.findall(r"`((?:lessons|method|templates|tools|guide|setup|recipes)/[A-Za-z0-9._/-]+)`", t):
                if f != "guide/progress.md":
                    self.assertTrue(os.path.exists(os.path.join(ROOT, f)), (n, f))

    def test_progress_is_the_persons_file_and_never_shipped(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, G.PROGRESS)))

    def test_the_intake_asks_the_branch_question_and_maps_only_real_branches(self):
        with open(os.path.join(ROOT, "setup", "intake.md"), encoding="utf-8") as fh:
            t = fh.read()
        self.assertNotIn("written yet", t)
        self.assertIn("guide/README.md", t)
        self.assertIn("What do you want it doing for you in two weeks?", t)
        rows = re.findall(r"^   \| [^|]+ \| ([^|]+) \|$", t, re.M)
        letters = {x for r in rows[1:] for x in re.findall(r"\b([A-Z])\b", r)}
        self.assertTrue(letters and letters <= set(G.BRANCHES), letters)

    def test_no_paid_tier(self):
        bad = re.compile(r"paid tier|\bPaid \|", re.I)
        for base, dirs, files in os.walk(ROOT):
            rel = os.path.relpath(base, ROOT)
            if rel.split(os.sep)[0] in ("guide", "setup"):
                for f in files:
                    with open(os.path.join(base, f), encoding="utf-8") as fh:
                        self.assertIsNone(bad.search(fh.read()), f)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "community")))


class Part4(Base):
    def fails4(self, lid, words, **kw):
        rc, o = self.check(lid, **kw)
        self.assertEqual(rc, 1, (lid, o))
        self.assertIn(words, o)
        self.assertNotIn(lid, self.passed())
        return o

    def test_4_1_needs_a_running_session_and_a_dated_row_saved_in_git(self):
        self.through("3.3")
        self.fails4("4.1", "no remote control session is running here (start one: lesson 4.1 step 1)")
        self.put("rc", "")
        self.fails4("4.1", "no dated row about remote control")
        base = self.read("docs/live-facts.md")
        for bad in (self.RC_ROW % "2026-02-30", self.RC_ROW % "someday", self.RC_ROW % "2999-01-01",
                    self.RC_ROW % (G.today() + " *(unverified: phone not with me)*"),
                    "| Backups | nightly copy | not remote control | me | %s |\n" % G.today().replace("|", "")):
            self.save({"docs/live-facts.md": base + bad})
            self.fails4("4.1", "no dated row about remote control")
        self.write("docs/live-facts.md", base + self.RC_ROW % G.today())
        self.assertIn("docs/live-facts.md isn't saved in git yet", self.direct(G.c41))     # in-process, so 2.4 isn't taken off first
        self.save({})
        rc, o = self.check("4.1")
        self.assertEqual(rc, 0, o)
        self.assertNotIn("4242", o)
        self.assertIn("remote-control", self.read("../state/pgrep_args"))
        os.unlink(os.path.join(self.s, "rc"))                    # the terminal was closed: the recorded pass stays ...
        rc, o = self.g("status")
        self.assertNotIn("No longer passed", o)
        self.assertRegex(o, r"passed\s+4\.1")
        self.fails4("4.1", "no remote control session is running here")      # ... and only  check 4.1  looks for the process again

    def test_4_1_does_not_count_a_shell_or_its_own_parents(self):
        from unittest import mock
        me, parent = os.getpid(), os.getppid()
        lines = {str(parent): "bash -c echo claude remote-control --help; python3 tools/guide check 4.1",
                 "7001": "bash -c sleep 9 # claude remote-control", "7002": "vim notes/claude remote-control",
                 "7003": "claude remote-control --name desk", "7004": "/usr/bin/node /x/claude-code/cli.js remote-control"}

        def fake(cmd, cwd=None, timeout=30):
            if cmd[0] == "pgrep":
                self.assertEqual(cmd[1:3], ["-u", str(os.getuid())])
                return 0, "\n".join(p for p in want) + "\n"
            return (0, lines[cmd[-1]] + "\n") if cmd[-1] in lines else (1, "")
        with mock.patch.object(G, "run", fake):
            for want, n in (([str(parent), "7001", "7002"], 0), ([str(me), str(parent), "7003"], 1), (["7003", "7004"], 2)):
                self.assertEqual(G.remote_sessions(), n, want)

    def test_4_1_counts_the_remote_control_session_it_runs_inside(self):
        """The person's only session is the one their agent runs the check from: its claude remote-control is an ancestor."""
        self.through("3.3")
        self.arrange("4.1")
        os.unlink(os.path.join(self.s, "rc"))                    # no stand-in session: only the faked processes below
        parent, real = str(os.getppid()), G.run

        def fake(cmd, cwd=None, timeout=30):
            if cmd[0] == "pgrep":
                return 0, parent + "\n"
            if cmd[0] == "ps" and cmd[-1] == parent:
                return 0, "/home/you/.local/bin/claude remote-control --name desk\n"
            return real(cmd, cwd=cwd, timeout=timeout)
        rc, o = self.inproc("4.1", G.boot_time(), run=fake)
        self.assertEqual(rc, 0, o)
        self.assertIn("PASSED 4.1", o)

    def test_4_2_a_clock_step_is_not_a_restart(self):
        self.through("4.1")
        seen, passed = self.started_at_41(), self.passed_at_41()
        self.assertIsNotNone(passed)
        self.arrange("4.2")
        self.fails4("4.2", "this computer hasn't restarted since 4.1 passed", boot=seen + 1)   # the clock moved one second
        self.fails4("4.2", "this computer hasn't restarted since 4.1 passed", boot=passed)
        rc, o = self.check("4.2", boot=passed + 30)                  # a real start after 4.1 passed
        self.assertEqual(rc, 0, o)

    def test_4_2_still_reads_an_older_4_1_row(self):
        self.through("4.1")
        seen = self.started_at_41()
        text = re.sub(r"; passed at \d+", "", self.read(G.PROGRESS))
        self.assertNotIn("passed at", text)
        self.write(G.PROGRESS, text)
        self.arrange("4.2")
        self.fails4("4.2", "this computer hasn't restarted since 4.1 passed", boot=seen)
        rc, o = self.check("4.2", boot=seen + 60)
        self.assertEqual(rc, 0, o)

    def test_4_1_passing_again_after_the_restart_keeps_the_first_start(self):
        self.through("4.1")
        seen, at = self.started_at_41(), self.passed_at_41()
        rc, o = self.inproc("4.1", at + 1)                       # restarted, then checked 4.1 again to see the session came back
        self.assertEqual(rc, 0, o)
        self.assertEqual((self.started_at_41(), self.passed_at_41()), (seen, at))
        self.arrange("4.2")
        rc, o = self.check("4.2", boot=at + 1)
        self.assertEqual(rc, 0, o)

    def test_4_1_knows_a_session_from_a_file_named_after_it(self):
        pat = re.compile(G.REMOTE)
        for yes in ("claude remote-control", "claude remote-control --name desk", "/usr/bin/node /x/claude-code/cli.js remote-control",
                    "claude --remote-control", "/home/you/.local/bin/claude --model x --remote-control"):
            self.assertTrue(pat.search(yes), yes)
        for no in ("less recipes/remote-control/README.md", "grep remote-control x", "claude remote-controller", "vim remote-control.md",
                   "python3 tools/guide check 4.1", "claude"):
            self.assertFalse(pat.search(no), no)

    def test_4_1_on_windows_says_it_is_not_checked(self):
        from unittest import mock
        with mock.patch.object(G.os, "name", "nt"):
            self.assertIn("not checked on Windows yet", G.c41(G.Repo(self.repo)))

    def test_4_2_needs_a_restart_after_4_1_and_a_tested_note(self):
        self.through("4.1")
        day = G.datetime.timedelta(days=1)
        today = G.datetime.date.today()
        t41 = self.started_at_41()
        self.assertIsNotNone(t41)
        for same in (t41, t41 - 3600):                           # the same start 4.1 saw, or an earlier one: no restart
            self.fails4("4.2", "this computer hasn't restarted since 4.1 passed (restart it: lesson 4.2 step 1)", boot=same)
        self.assertIn("skip 4.2", self.fails4("4.2", "can't read when this computer started", boot=None))
        self.fails4("4.2", "'Comes back by itself' is missing or empty")
        self.save({"notes/after-reboot.md": "## Comes back by itself\n\nmy files and the service\n\n## Needs me\n\n## Tested\n\n%s restarted\n" % today})
        self.fails4("4.2", "'Needs me' is missing or empty")
        good = "## Comes back by itself\n\nmy files and the service\n\n## Needs me\n\nunlocking the vault myself\n\n## Tested\n\n%s: restarted, as listed\n"
        self.save({"notes/after-reboot.md": good % (today - day) + "\n## Later\n\n%s\n" % today})
        self.fails4("4.2", "no date in 'Tested' on or after the last start")
        self.write("notes/after-reboot.md", good % today)
        self.fails4("4.2", "notes/after-reboot.md isn't saved in git yet")
        self.save({})
        rc, o = self.check("4.2")
        self.assertEqual(rc, 0, o)
        rc, o = self.g("status")                                 # trusted once recorded, the way 3.2 is: no restart is asked for again
        self.assertRegex(o, r"passed\s+4\.2")
        os.unlink(os.path.join(self.s, "rc"))                    # the session isn't running after the restart: nothing drops
        rc, o = self.g("status")
        self.assertNotIn("No longer passed", o)
        self.save({"docs/live-facts.md": self.read("docs/live-facts.md").replace("| Remote control |", "| Nothing |")})
        rc, o = self.g("status")                                 # 4.1 really drops: a proven restart stays proven
        self.assertIn("No longer passed: 4.1", o)
        self.assertRegex(o, r"passed\s+4\.2")

    def test_4_2_says_skip_when_4_1_was_skipped_or_on_windows(self):
        from unittest import mock
        self.through("3.3")
        self.assertEqual(self.g("skip", "4.1", "no phone app here yet")[0], 0)
        self.assertIn("skip 4.2", self.direct(G.c42))
        with mock.patch.object(G.os, "name", "nt"):
            self.assertIn("skip 4.2", G.c42(G.Repo(self.repo)))

    def test_boot_date_is_a_real_day_or_none(self):
        b = G.boot_date()
        self.assertTrue(b is None or b <= G.datetime.date.today(), b)
        t = G.boot_time()
        self.assertTrue(t is None or 0 < t <= G.datetime.datetime.now().timestamp(), t)

    def test_4_3_needs_the_health_check_a_mark_and_a_revert_after_it(self):
        self.through("4.2")
        self.fails4("4.3", "no before-... mark in your history")
        self.git("tag", "before-nothing")
        self.fails4("4.3", "no undo made with git revert after the mark")
        self.write("a.md", "a\n")
        self.git("add", "a.md")
        self.git("commit", "-qm", "a")
        self.git("revert", "--no-edit", "HEAD")                  # an undo made BEFORE the mark does not count
        self.git("tag", "-d", "before-nothing")
        self.git("tag", "before-late")
        self.push()
        self.fails4("4.3", "no undo made with git revert after the mark")
        self.git("checkout", "-q", "-b", "side")                 # a mark that isn't in this history does not count either
        self.write("b.md", "b\n")
        self.git("add", "b.md")
        self.git("commit", "-qm", "b")
        self.git("revert", "--no-edit", "HEAD")
        self.git("tag", "before-side")
        self.git("checkout", "-q", "main")
        self.git("tag", "-d", "before-late")
        self.fails4("4.3", "no before-... mark in your history")
        self.git("tag", "-d", "before-side")
        self.arrange("4.3")
        rc, o = self.check("4.3")
        self.assertEqual(rc, 0, o)
        self.save({"CLAUDE.md": "Work for <OWNER>. " + "x " * 200})   # the health check itself fails: a blank in the rules
        self.fails4("4.3", "the health check doesn't pass yet")

    def test_4_4_needs_every_section_a_match_a_fresh_date_and_a_push(self):
        self.through("4.3")
        self.fails4("4.4", "there is no notes/restore-drill.md yet")
        today = G.datetime.date.today()
        self.save({"notes/restore-drill.md": (self.DRILL % (today, self.MATCHED)).replace("an empty temporary folder", "")})
        self.fails4("4.4", "'Restored into' is missing or empty")
        for res in ("It did not match: two files differ.", "Mismatch in memory/", "the copy was there, I think",
                    "The files didn't match.", "It doesn't match.", "Nothing matched.", "3 of 10 matched, 7 unmatched.",
                    "Some could not be matched.", "Matched: 3 of 10, the rest didn't match.", "Matched, but 2 files don't all match.",
                    "Matched 400 of 412 files; 12 differ.", "Match: the same tree id in both.", "Matched: tree abc = abc",
                    "Matched: tree %s = %s, but 2 files don't match." % (self.TREE, self.TREE)):
            self.save({"notes/restore-drill.md": self.DRILL % (today, res)})
            self.fails4("4.4", "doesn't start with 'Matched: tree <id> = <id>'")
        self.save({"notes/restore-drill.md": self.DRILL % (today, "Matched: tree %s = %s" % (self.TREE, "f" * 40))})
        self.fails4("4.4", "the two tree ids differ")
        old = today - G.datetime.timedelta(days=36)
        self.save({"notes/restore-drill.md": self.DRILL % (old, self.MATCHED)})
        self.fails4("4.4", "the drill is older than 35 days: do it again")
        self.write("notes/restore-drill.md", self.DRILL % (today, self.MATCHED))
        self.fails4("4.4", "notes/restore-drill.md isn't saved in git yet")
        self.git("add", "-A")
        self.git("commit", "-qm", "drill")
        self.fails4("4.4", "your last commits aren't on GitHub yet (push them)")
        self.push()
        self.assertEqual(self.check("2.2")[0], 0)                # 4.4 stands on 2.2, which the failed push took off
        rc, o = self.check("4.4")
        self.assertEqual(rc, 0, o)
        self.put("vis", "PUBLIC\n")
        self.fails4("4.4", "doesn't say this repo is private")

    def test_next_after_the_trunk_with_no_branch_lists_every_branch_file(self):
        for l in G.LESSONS:
            if l[0] == "0.3":
                self.assertEqual(self.g("skip", "0.3", "I will pick a branch later")[0], 0)
                continue
            self.arrange(l[0])
            rc, o = self.check(l[0])
            self.assertEqual(rc, 0, (l[0], o))
        rc, o = self.g("next")
        self.assertEqual(rc, 0, o)
        self.assertIn("None is picked yet", o)
        for k, v in G.BRANCHES.items():
            self.assertIn("%s, %s:  guide/%s" % (k, v[0], v[2]), o)
        self.assertIn("(needs D first)", o)
        self.assertIn("have no check", o)
        self.assertIn("Branches: none picked yet", self.g("status")[1])

    def test_next_and_status_name_the_picked_branch_files_and_what_comes_first(self):
        self.through("4.4")
        self.assertEqual(self.g("branch", "F", "they sell to people and want nothing missed")[0], 0)
        rc, o = self.g("next")
        self.assertEqual(rc, 0, o)
        self.assertIn("First, because F needs it: D, Email, calendar and mornings:  guide/branch-d-email-calendar-mornings.md", o)
        self.assertIn("F, Customers:  guide/branch-f-customers.md", o)
        self.assertNotIn("branch-b-", o)
        rc, o = self.g("status")
        self.assertIn("guide/branch-f-customers.md", o)
        self.assertIn("no check", o)


class Findings(Base):
    """Written against reproduced findings; each fails on the code before the fix."""

    def victim(self):
        v = os.path.join(self.tmp, "victim")
        with open(v, "w") as fh:
            fh.write("keep me\n")
        return v

    def test_a_link_at_the_progress_temp_name_is_not_written_through(self):
        v = self.victim()
        os.makedirs(os.path.join(self.repo, "guide"), exist_ok=True)
        os.symlink(v, os.path.join(self.repo, G.PROGRESS + ".tmp"))
        rc, o = self.g("skip", "2.3", "no old chats")
        self.assertEqual(rc, 0, o)
        self.assertEqual(open(v).read(), "keep me\n")
        self.assertIn("| 2.3 | skipped |", self.read(G.PROGRESS))
        os.unlink(os.path.join(self.repo, G.PROGRESS))
        os.symlink(v, os.path.join(self.repo, G.PROGRESS))           # a link at the file itself is replaced, not followed
        self.assertEqual(self.g("skip", "2.4", "no old notes")[0], 0)
        self.assertEqual(open(v).read(), "keep me\n")
        self.assertFalse(os.path.islink(os.path.join(self.repo, G.PROGRESS)))

    def test_links_where_the_account_note_is_written_are_not_followed(self):
        for name in (G.CONFIRMED + ".tmp", G.CONFIRMED):
            v = self.victim()
            d = os.path.join(self.repo, "local/guide")
            shutil.rmtree(d, True)
            os.makedirs(d)
            os.symlink(v, os.path.join(self.repo, name))
            rc, o = self.tty("github", "pat")
            self.assertEqual(rc, 0, (name, o))
            self.assertEqual(open(v).read(), "keep me\n", name)
            self.assertIn("github", json.loads(self.read(G.CONFIRMED)))

    def test_the_limits_of_the_terminal_question_are_said_exactly(self):
        # A same-user agent with a pty of its own can answer (the tty() helper below is exactly that), and can write the note.
        rc, o = self.tty("github", "pat")
        self.assertEqual(rc, 0, o)
        self.write(G.CONFIRMED, json.dumps({"github": "github:42:pat"}))
        doc = " ".join(G.__doc__.split())
        for w in ("What this stops, and what it doesn't", "does NOT stop an agent running as your user", "a terminal of its own",
                  "(a pty)", "writes local/guide/confirmed.json or guide/progress.md itself", "not a determined agent"):
            self.assertIn(w, doc)
        self.assertNotIn("no agent answers for you", self.read("guide/README.md"))
        for f in ("2.1-the-right-github-account.md", "3.1-the-right-vault.md"):
            t = " ".join(self.read("guide/" + f).split())
            self.assertIn("What this stops, and what it doesn't", t, f)
            self.assertIn("does **not** stop an agent running as you that opens a terminal of its own", t, f)
            self.assertNotIn("It can't answer step 3 for you", t, f)
        self.assertNotIn("no agent answers for you", " ".join(self.read("guide/README.md").split()))

    def test_a_hand_written_3_2_row_is_kept_and_the_tool_says_so(self):
        self.through("3.1")
        with open(os.path.join(self.repo, G.PROGRESS), "a") as fh:
            fh.write("| 3.2 | passed | 2027-01-01 | its check passed |\n")
        rc, o = self.g("status")
        self.assertRegex(o, r"passed\s+3\.2")
        self.assertIn("a recorded 3.2 pass is trusted as written", " ".join(G.__doc__.split()))



if __name__ == "__main__":
    unittest.main()
