"""Tests for tools/team. Stand-ins for claude, systemctl and launchctl; nothing is started on this computer. Run: tools/run-tests"""
import importlib.machinery
import importlib.util
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
import types
import unittest
import xml.dom.minidom
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_guide as TG  # noqa: E402

sys.dont_write_bytecode = True
TOOL = os.path.join(TG.ROOT, "tools", "team")
_l = importlib.machinery.SourceFileLoader("team_tool", TOOL)
T = importlib.util.module_from_spec(importlib.util.spec_from_loader("team_tool", _l))
_l.exec_module(T)


def naps(nap):
    """Replace the sleep tools/team calls, under its own name, and nobody else's: subprocess sleeps too while it waits, and
    with time.sleep itself patched a run failed now and then (2026-11-30)."""
    own = types.SimpleNamespace(**{k: v for k, v in vars(time).items() if not k.startswith("__")})
    own.sleep = nap
    return mock.patch.object(T, "time", own)


TEAM = {"main": "Main", "projects": [{"slug": "mail", "name": "Mail"}, {"slug": "site", "name": "My site"}]}
CTL = '''#!/bin/sh
echo "$(basename "$0") $*" >> "%s/ctl.log"
[ -e "%s/ctl_fail" ] && exit 1
for x; do last="$x"; done
case "$*" in
  *enable*--now*) case "$*" in *disable*) rm -f "%s/on_$last" ;; *) touch "%s/on_$last" ;; esac ;;
  *is-active*) [ -e "%s/on_$last" ] ;;
esac
'''


class Base(TG.Base):
    def setUp(self):
        TG.Base.setUp(self)
        for n in ("systemctl", "launchctl"):
            with open(os.path.join(self.bin, n), "w") as fh:
                fh.write(CTL % ((self.s,) * 5))
            os.chmod(os.path.join(self.bin, n), 0o755)
        self.arrange("1.3")
        self.save({"config/team.json": json.dumps(TEAM)})
        for k, v in (("PATH", self.env["PATH"]), ("HOME", self.home)):
            p = mock.patch.dict(os.environ, {k: v})
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(T.os, "geteuid", lambda: 1000)
        p.start()
        self.addCleanup(p.stop)
        old = os.getcwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, old)
        self.said = []
        p = mock.patch.object(T, "out", lambda t="": self.said.append(str(t)))
        p.start()
        self.addCleanup(p.stop)

    def ready(self):
        for lid in ("0.1", "1.1"):
            self.arrange(lid)
            self.check(lid)
        self.arrange("2.1")
        self.check("2.1")
        self.check("2.2")
        self.arrange("1.2")
        self.check("1.2")
        self.assertEqual(self.check("1.3")[0], 0)

    def t(self, *a, system="linux"):
        del self.said[:]
        with mock.patch.object(T, "system", lambda: system):
            rc = T.main(list(a))
        return rc, "\n".join(self.said)

    def log(self):
        try:
            with open(os.path.join(self.s, "ctl.log")) as fh:
                return fh.read()
        except OSError:
            return ""

    def units(self):
        d = os.path.join(self.home, ".config/systemd/user")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def begin(self, *slugs):
        for s in slugs:
            p = os.path.join(self.home, ".claude/projects/x")
            os.makedirs(p, exist_ok=True)
            open(os.path.join(p, T.load_ids(self.repo)[s] + ".jsonl"), "w").close()


class Plan(Base):
    def test_plan_shows_every_file_command_and_undo_and_changes_nothing(self):
        for s in ("linux", "mac", "windows"):
            rc, o = self.t("plan", "--system", s)
            self.assertEqual(rc, 0, o)
            for w in ("File: ", "Run:  ", "Undo: ", "(mail)", "(site)", "Nothing was changed."):
                self.assertIn(w, o)
        self.assertEqual((self.log(), self.units(), os.path.exists(T.STATE)), ("", [], False))

    def test_the_mac_file_is_a_real_plist_and_starts_at_sign_in_and_comes_back(self):
        d = plistlib.loads(T.mac_item(self.repo, "mail", "Mail")["text"].encode())
        self.assertTrue(d["RunAtLoad"] and d["KeepAlive"])
        self.assertEqual(d["ProgramArguments"][-2:], ["run", "mail"])
        self.assertEqual(d["WorkingDirectory"], self.repo)
        self.assertNotIn("StandardOutPath", d)

    def test_the_windows_design_is_valid_xml_needs_no_admin_and_cannot_be_run(self):
        t = T.windows_item(self.repo, "mail", "Mail")["text"]
        xml.dom.minidom.parseString(t.replace(' encoding="UTF-16"', ""))
        self.assertIn("LeastPrivilege", t)
        self.assertIn("LogonTrigger", t)
        self.ready()
        for c in ("up", "down"):
            with mock.patch.dict(T.ITEM, {"windows": T.linux_item}):
                rc, o = self.t(c, system="windows")
            self.assertEqual((self.log(), self.units()), ("", []))
            self.assertEqual(rc, 1)
            self.assertIn("isn't built yet", o)

    def test_odd_folders_are_quoted_in_the_unit(self):
        it = T.linux_item('/x/a b/100% "x" $y', "mail", "Mail")["text"]
        self.assertIn('"/x/a b/100%% \\"x\\" $$y/tools/team" run mail', it)
        with self.assertRaises(T.Stop):
            T.linux_item("/x/a\nExecStart=/bin/evil", "mail", "Mail")

    def test_the_team_file_is_checked_before_anything(self):
        P = {"slug": "mail", "name": "Mail"}
        for bad in ({"main": "a\nb"}, {"main": "x", "projects": [dict(P, slug="../x")]}, {"main": "-x"}, {"main": "x", "projects": [P, P]},
                    {"main": "x", "projects": [dict(P, name="$(id)")]}, {"main": "x", "projects": [dict(P, name="--dangerously-skip-permissions")]},
                    {"main": "x", "projects": [dict(P, extra=1)]}, {"main": "x", "projects": [dict(P, slug="p%d" % i, name="P%d" % i) for i in range(8)]},
                    {"main": "x", "flags": []}, [], {"main": "Mail", "projects": [P]}, {"main": 1}, {"main": "x", "projects": [dict(P, slug="main")]}):
            self.write("config/team.json", json.dumps(bad))
            for c in ("plan", "up"):
                self.assertEqual(self.t(c)[0], 1, bad)
        self.assertEqual((self.log(), self.units()), ("", []))


class Up(Base):
    def test_not_before_the_rules_and_the_right_account(self):
        rc, o = self.t("up")
        self.assertEqual(rc, 1, o)
        self.assertIn("Lesson 1.1 has to pass first" if "1.1" in o else "has to pass first", o)
        self.ready()
        self.put("gh_user", "9\tsomeone\n")
        rc, o = self.t("up")
        self.assertIn("DIFFERENT", o)
        self.put("gh_user", "42\tpat\n")
        self.check("2.1")
        self.save({".claude/settings.json": "{}"})
        self.assertEqual(self.t("up")[0], 1)
        self.assertEqual((self.log(), self.units()), ("", []))

    def test_never_as_root(self):
        self.ready()
        with mock.patch.object(T.os, "geteuid", lambda: 0):
            rc, o = self.t("up")
        self.assertEqual((rc, self.units()), (1, []))
        self.assertIn("root", o)

    def test_up_then_up_again_then_down_then_up_is_the_same_chats(self):
        self.ready()
        rc, o = self.t("up")
        self.assertEqual(rc, 0, o)
        self.assertEqual(len(self.units()), 3)
        for u in self.units():
            self.assertIn("systemctl --user enable --now " + u, self.log())
            self.assertIn("enable --now " + u, o)
        ids = T.load_ids(self.repo)
        self.assertEqual(len(set(ids.values())), 3)
        self.assertEqual(os.stat(T.STATE).st_mode & 0o777, 0o600)
        self.assertNotIn(ids["mail"], o)
        n = self.log().count("enable --now")
        rc, o = self.t("up")
        self.assertEqual((rc, self.log().count("enable --now")), (0, n))
        self.begin("main", "mail", "site")
        other = os.path.join(self.home, ".config/systemd/user/aios-other.service")
        with open(other, "w") as fh:
            fh.write("# someone else's\n")
        rc, o = self.t("down")
        self.assertEqual((rc, self.units()), (0, ["aios-other.service"]), o)
        self.assertTrue(all(T.transcript(i) for i in ids.values()))
        self.assertEqual(self.t("up")[0], 0)
        self.assertEqual(T.load_ids(self.repo), ids)
        self.assertEqual(self.git("status", "--porcelain", "--", "local", "config").strip(), "")

    def test_mac_up_and_down(self):
        self.ready()
        rc, o = self.t("up", system="mac")
        self.assertEqual(rc, 0, o)
        d = os.path.join(self.home, "Library/LaunchAgents")
        self.assertEqual(len(os.listdir(d)), 3)
        self.assertEqual(self.log().count("launchctl bootstrap gui/"), 3)
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (1, "") if c[:2] == ["launchctl", "print"] else real(c, **k)):
            rc, o = self.t("down", system="mac")
        self.assertEqual((rc, os.listdir(d)), (0, []), o)

    def test_a_file_we_did_not_make_is_never_replaced_or_removed(self):
        self.ready()
        p = T.linux_item(self.repo, "mail", "Mail")["path"]
        os.makedirs(os.path.dirname(p))
        with open(p, "w") as fh:
            fh.write("theirs\n")
        self.assertEqual(self.t("up")[0], 1)
        self.assertEqual((open(p).read(), self.units()), ("theirs\n", [os.path.basename(p)]))
        os.unlink(p)
        self.t("up")
        with open(p, "w") as fh:
            fh.write("theirs now\n")
        rc, o = self.t("down")
        self.assertEqual((rc, open(p).read()), (1, "theirs now\n"))
        os.unlink(p)
        real = os.path.join(self.tmp, "real.service")
        with open(real, "w") as fh:
            fh.write(T.linux_item(self.repo, "mail", "Mail")["text"])
        os.symlink(real, p)
        self.assertEqual(self.t("up")[0], 1)
        self.t("down")
        self.assertTrue(os.path.islink(p) and os.path.exists(real))

    def test_a_start_that_fails_is_said_and_is_not_success(self):
        self.ready()
        self.put("ctl_fail", "")
        rc, o = self.t("up")
        self.assertEqual(rc, 1)
        self.assertIn("that failed", o)

    def test_a_chat_that_will_not_stop_keeps_its_file(self):
        self.ready()
        self.t("up")
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (1, "no") if "disable" in c else real(c, **k)):
            rc, o = self.t("down")
        self.assertEqual((rc, len(self.units())), (1, 3))
        self.assertIn("still running", o)

    def test_down_keeps_the_file_when_it_cannot_tell_if_the_chat_stopped(self):
        # no systemctl on this PATH: the stop didn't happen and neither did the look, so the chat may be running
        self.ready()
        self.t("up")
        os.unlink(os.path.join(self.bin, "systemctl"))
        with mock.patch.dict(os.environ, {"PATH": self.bin}):
            with mock.patch.object(T, "find_top", lambda: self.repo):
                rc, o = self.t("down")
        self.assertEqual((rc, len(self.units())), (1, 3), o)
        self.assertIn("can't tell", o)

    def test_down_keeps_the_file_when_the_session_cannot_be_reached(self):
        self.ready()
        self.t("up")
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (1, "Failed to connect to bus") if c[0] == "systemctl" else real(c, **k)):
            rc, o = self.t("down")
        self.assertEqual((rc, len(self.units())), (1, 3), o)

    def test_down_tidies_a_chat_that_is_known_to_be_stopped(self):
        self.ready()
        self.t("up")
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (3 if "is-active" in c else 1, "") if c[0] == "systemctl" else real(c, **k)):
            rc, o = self.t("down")
        self.assertEqual((rc, self.units()), (0, []), o)

    def test_local_must_stay_out_of_git(self):
        self.ready()
        self.write("local/x", "x")
        self.git("add", "-f", "local/x")
        self.assertEqual(self.t("up")[0], 1)
        self.git("rm", "-q", "--cached", "local/x")
        self.save({".gitignore": "*.pyc\nlocal/guide/\nlocal/x\n"})
        rc, o = self.t("up")
        self.assertEqual(rc, 1)
        self.assertIn("local/ must be ignored", o)
        self.assertEqual(self.units(), [])

    def test_status_is_only_good_when_every_chat_runs_and_has_a_conversation(self):
        self.ready()
        self.assertEqual(self.t("status")[0], 1)
        self.t("up")
        rc, o = self.t("status")
        self.assertEqual(rc, 1)
        self.assertIn("no conversation yet", o)
        self.begin("main", "mail")
        self.assertEqual(self.t("status")[0], 1)
        self.begin("site")
        self.assertEqual(self.t("status")[0], 0)
        os.unlink(os.path.join(self.s, "on_" + self.units()[0]))
        rc, o = self.t("status")
        self.assertEqual(rc, 1)
        self.assertIn("NOT RUNNING", o)

    def test_two_repos_do_not_share_units(self):
        self.assertNotEqual(T.linux_item("/a", "mail", "M")["path"], T.linux_item("/b", "mail", "M")["path"])


class Chat(Base):
    def test_the_first_time_uses_our_id_and_after_that_resumes_it(self):
        sid = "01234567-89ab-cdef-0123-456789abcdef"
        a = T.chat_args("/x/claude", sid, "My site", False)
        self.assertEqual(a[:5], ["/x/claude", "--session-id", sid, "--name", "My site"])
        b = T.chat_args("/x/claude", sid, "My site", True)
        self.assertEqual(b[:3], ["/x/claude", "--resume", sid])
        for x in (a, b):
            self.assertEqual(x[-2:], ["--remote-control", "My site"])
            self.assertEqual(x[x.index("--permission-mode") + 1], "default")
            self.assertNotIn("bypass", " ".join(x))
            self.assertNotIn("dangerously", " ".join(x))

    def test_no_chrome_inside_wsl(self):
        with mock.patch("builtins.open", mock.mock_open(read_data="Linux Microsoft WSL2")):
            self.assertFalse(T.chrome_ok())

    def test_run_gives_it_a_terminal_resumes_and_logs_nothing_it_says(self):
        self.ready()
        self.t("up")
        self.begin("mail")
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write('#!/bin/sh\n[ -t 0 ] && [ -t 1 ] && echo tty > "%s/ran"\npwd >> "%s/ran"; echo "$@" >> "%s/ran"; echo PRIVATE-TALK\n' % ((self.s,) * 3))
        with mock.patch.object(T, "system", lambda: "linux"):
            self.assertEqual(T.cmd_run(T.find_top(), "mail", once=True), 0)
        with open(os.path.join(self.s, "ran")) as fh:
            ran = fh.read().split("\n")
        self.assertEqual(ran[:2], ["tty", os.path.realpath(self.repo)])
        self.assertIn("--resume " + T.load_ids(self.repo)["mail"], ran[2])
        self.assertNotIn("PRIVATE", "\n".join(self.said))

    def test_run_never_opens_a_chat_nobody_has_said_hello_to(self):
        self.ready()
        self.t("up")
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write('#!/bin/sh\ntouch "%s/opened"\n' % self.s)
        self.assertEqual(T.cmd_run(T.find_top(), "mail", once=True), 3)
        self.assertFalse(os.path.exists(os.path.join(self.s, "opened")))

    def test_run_unknown_chat(self):
        self.assertEqual(self.t("run", "nope")[0], 1)
        self.assertEqual(self.t("run", "../x")[0], 1)

    def test_short_runs_wait_longer_and_never_more_than_the_cap(self):
        self.ready()
        self.t("up")
        self.begin("mail")
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write("#!/bin/sh\nexit 1\n")
        waits = []

        def nap(s):
            waits.append(s)
            if len(waits) == 8:
                raise KeyboardInterrupt
        with naps(nap), self.assertRaises(KeyboardInterrupt):
            T.cmd_run(T.find_top(), "mail")
        self.assertEqual(waits, [10, 20, 40, 80, 160, 300, 300, 300])

    def test_stopping_the_service_stops_the_chat_and_does_not_start_it_again(self):
        self.ready()
        self.t("up")
        self.begin("mail")
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write('#!/bin/sh\necho x >> "%s/starts"; exec sleep 60\n' % self.s)
        shim = "import os, runpy; os.geteuid = lambda: 1000; runpy.run_path('tools/team', run_name='__main__')"   # as Base does: never root
        p = subprocess.Popen([sys.executable, "-c", shim, "run", "mail"], cwd=self.repo, env=self.env, stdout=subprocess.DEVNULL)
        import time
        for _ in range(100):
            if os.path.exists(os.path.join(self.s, "starts")):
                break
            time.sleep(0.1)
        p.terminate()
        self.assertEqual(p.wait(20), 0)
        with open(os.path.join(self.s, "starts")) as fh:
            self.assertEqual(fh.read(), "x\n")

    def test_hello_is_for_a_person_at_a_terminal(self):
        p = subprocess.run([sys.executable, "tools/team", "hello"], cwd=self.repo, env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
        self.assertEqual(p.returncode, 1)
        self.assertIn(b"your own terminal", p.stdout)


class Findings(Base):
    """Each test here was written against a reproduced finding and fails on the code before the fix."""

    def no_claude_path(self):
        nobin = os.path.join(self.tmp, "nobin")
        os.makedirs(nobin)
        for n in ("git", "systemctl", "launchctl"):
            src = os.path.join(self.bin, n) if n != "git" else shutil.which("git")
            os.symlink(src, os.path.join(nobin, n))
        p = mock.patch.dict(os.environ, {"PATH": nobin})
        p.start()
        self.addCleanup(p.stop)
        self.assertIsNone(shutil.which("claude"))

    def other_unit(self, name, text):
        p = os.path.join(self.home, ".config/systemd/user", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(text)
        return p

    def test_down_and_status_work_without_claude_on_the_path(self):
        self.ready()
        self.assertEqual(self.t("up")[0], 0)
        self.begin("main", "mail", "site")
        self.no_claude_path()
        rc, o = self.t("status")
        self.assertEqual(rc, 0, o)
        self.assertNotIn("isn't installed", o)
        self.assertEqual(o.count("running"), 3)
        rc, o = self.t("down")
        self.assertEqual((rc, self.units()), (0, []), o)
        self.assertIn("Removed", o)
        for c in ("plan", "up"):                      # what does need Claude Code still says so, and changes nothing
            rc, o = self.t(c)
            self.assertEqual(rc, 1)
            self.assertIn("isn't installed", o)
        self.assertEqual(self.units(), [])

    def test_mac_down_and_status_work_without_claude_on_the_path(self):
        self.ready()
        self.assertEqual(self.t("up", system="mac")[0], 0)
        self.no_claude_path()
        rc, o = self.t("status", system="mac")
        self.assertNotIn("isn't installed", o)
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (1, "") if c[:2] == ["launchctl", "print"] else real(c, **k)):
            rc, o = self.t("down", system="mac")
        self.assertEqual((rc, os.listdir(os.path.join(self.home, "Library/LaunchAgents"))), (0, []), o)

    def test_down_finds_every_unit_of_this_repo_without_team_json_and_only_those(self):
        self.ready()
        self.assertEqual(self.t("up")[0], 0)
        mine = self.units()
        os.unlink(os.path.join(self.repo, T.STATE))
        shutil.rmtree(os.path.join(self.repo, "local/team"))
        d = os.path.join(self.home, ".config/systemd/user")
        tg = T.tag(self.repo)
        extra = T.linux_item(self.repo, "oldchat", "Old")["text"]          # a chat that is no longer in config or ids
        self.other_unit("aios-%s-oldchat.service" % tg, extra)
        theirs = self.other_unit("aios-%s-nomark.service" % tg, "# someone else's\n")
        deep = self.other_unit("aios-%s-deep.service" % tg, "# a\n# b\n# c\n# %s for deep.\n" % T.MARK)
        wrong = self.other_unit("aios-%s-wrongslug.service" % tg, "# %s for another.\n" % T.MARK)
        elsewhere = self.other_unit("aios-abcdef-mail.service", T.linux_item("/some/other/repo", "mail", "Mail")["text"])
        plain = self.other_unit("aios-other.service", "# unrelated\n")
        rc, o = self.t("down")
        self.assertEqual(sorted(self.units()), sorted(os.path.basename(x) for x in (theirs, deep, wrong, elsewhere, plain)), o)
        for u in mine + ["aios-%s-oldchat.service" % tg]:
            self.assertIn("disable --now " + u, self.log())
        self.assertNotIn("nomark.service\n", self.log())
        self.assertEqual(rc, 1)                                                 # the lookalikes are said, not hidden
        self.assertIn("isn't mine", o)
        for f in (theirs, deep, wrong, elsewhere, plain):
            self.assertTrue(os.path.exists(f))
            self.assertNotIn("disable --now " + os.path.basename(f), self.log())

    def test_down_without_team_json_removes_mac_files_by_mark_too(self):
        self.ready()
        self.assertEqual(self.t("up", system="mac")[0], 0)
        shutil.rmtree(os.path.join(self.repo, "local/team"))
        os.unlink(os.path.join(self.repo, "config/team.json"))
        d = os.path.join(self.home, "Library/LaunchAgents")
        with open(os.path.join(d, "ai.aios.%s.nomark.plist" % T.tag(self.repo)), "w") as fh:
            fh.write("<plist/>")
        real = T.sh
        with mock.patch.object(T, "sh", lambda c, **k: (1, "") if c[:2] == ["launchctl", "print"] else real(c, **k)):
            rc, o = self.t("down", system="mac")
        self.assertEqual(os.listdir(d), ["ai.aios.%s.nomark.plist" % T.tag(self.repo)], o)

    def test_a_slug_with_two_dashes_is_refused_and_the_mac_file_is_always_xml(self):
        P = {"slug": "a--b", "name": "A"}
        self.write("config/team.json", json.dumps({"main": "Main", "projects": [P]}))
        for c in ("plan", "up"):
            self.assertEqual(self.t(c)[0], 1)
        self.assertEqual((self.log(), self.units()), ("", []))
        for slug in ("a-b", "ab-", "a" + "-b" * 11):
            self.assertEqual(T.SLUG.match(slug) is not None, True, slug)
            xml.dom.minidom.parseString(T.mac_item(self.repo, slug, "A")["text"])
        for bad in ("a--b", "a---b", "--a", "a--"):
            self.assertIsNone(T.SLUG.match(bad), bad)

    def test_down_still_removes_a_unit_an_older_version_made_for_a_double_dash_slug(self):
        self.ready()
        self.t("up")
        old = T.linux_item(self.repo, "a--b", "A")
        self.other_unit(os.path.basename(old["path"]), old["text"])
        rc, o = self.t("down")
        self.assertEqual((rc, self.units()), (0, []), o)

    def test_a_patched_nap_is_only_the_tools_own(self):
        def nap(_):
            raise RuntimeError("somebody else's nap")
        with naps(nap):
            # it has closed its output and still runs, so subprocess sleeps until it ends
            self.assertEqual(T.sh(["sh", "-c", "exec >&- 2>&-; sleep 0.3"], timeout=20)[0], 0)
            self.assertRaises(RuntimeError, T.time.sleep, 1)
            self.assertGreater(T.time.time(), 0)
        self.assertIs(T.time, time)

    def test_a_chat_with_no_conversation_waits_a_minute_and_looks_again(self):
        self.ready()
        self.t("up")
        waits = []

        def nap(s):
            waits.append(s)
            if len(waits) == 2:
                raise KeyboardInterrupt
        with naps(nap), self.assertRaises(KeyboardInterrupt):
            T.cmd_run(T.find_top(), "mail")
        self.assertEqual(waits, [60, 60])

    def test_sh_never_naps_itself(self):
        self.assertEqual([n for n in T.sh.__code__.co_names if n in ("time", "sleep")], [])

    def test_no_suite_patches_what_everybody_shares(self):
        shared = re.compile(r"""patch\.object\(\s*(?:\w+\.)*(?:time|subprocess)\s*,|patch\(\s*["'](?:\w+\.)*(?:time|subprocess)\.|(?<![\w.])(?:\w+\.)?(?:time|subprocess)\.\w+\s*=(?!=)""")
        for bad in ('mock.patch.object(T.time, "sleep", nap)', "patch('time.sleep')", "time.sleep = nap", "T.subprocess.run = x", "mock.patch.object(subprocess, 'run')"):  # a sample
            self.assertTrue(shared.search(bad), bad)
        for fine in ('mock.patch.object(T, "time", own)', "x = time.time()", "sleep=time.sleep", "if time.x == 1:", "own.sleep = nap"):
            self.assertFalse(shared.search(fine), fine)
        # ours by name: in somebody's own repo their tests are none of our business
        for n in ("recipes/agent-email/test_recipe.py", "recipes/crm-connectors/test_recipe.py",
                "recipes/crm-free/test_recipe.py", "recipes/drive-for-big-files/test_verified_copy.py",
                "recipes/git-as-bus/handoff/test_handoff.py", "recipes/new-employee-accounts/test_recipe.py",
                "recipes/remote-control/test_remote_control.py", "recipes/reorder-check/test_reorder.py",
                "recipes/supplier-catalog-mcp/tests/test_catalog.py", "tests/test_check_history.py",
                "tests/test_guide.py", "tests/test_install_and_doctor.py", "tests/test_macos_portability.py",
                "tests/test_run_tests.py", "tests/test_team.py", "tests/test_workflows.py"):
            if not os.path.exists(os.path.join(TG.ROOT, n)):      # somebody took a recipe out of their repo
                continue
            with open(os.path.join(TG.ROOT, n)) as fh:
                for i, line in enumerate(fh, 1):
                    if "# a sample" not in line:
                        self.assertFalse(shared.search(line), "%s:%d" % (n, i))

    def test_hello_and_run_refuse_root_and_start_nothing(self):
        self.ready()
        self.assertEqual(self.t("up")[0], 0)
        for n in ("main", "mail", "site"):
            self.begin(n)
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write('#!/bin/sh\ntouch "%s/opened"\n' % self.s)
        before = self.log()
        with mock.patch.object(T.os, "geteuid", lambda: 0), mock.patch.object(T.sys.stdin, "isatty", lambda: True), \
                mock.patch.object(T.sys.stdout, "isatty", lambda: True):
            self.begin_without_conversation("mail")
            for argv in (["hello"], ["run", "main"]):
                def nap(_):
                    raise RuntimeError("it would keep a chat running as root")
                with naps(nap):
                    rc, o = self.t(*argv)
                self.assertEqual(rc, 1, argv)
                self.assertIn("root", o)
        self.assertFalse(os.path.exists(os.path.join(self.s, "opened")))
        self.assertEqual(self.log(), before)

    def begin_without_conversation(self, slug):
        for f in os.listdir(os.path.join(self.home, ".claude/projects/x")):
            if f.startswith(T.load_ids(self.repo)[slug]):
                os.unlink(os.path.join(self.home, ".claude/projects/x", f))

    def test_up_does_not_take_over_a_file_that_only_mentions_our_mark(self):
        self.ready()
        p = T.linux_item(self.repo, "mail", "Mail")["path"]
        os.makedirs(os.path.dirname(p))
        with open(p, "w") as fh:
            fh.write("[Service]\nExecStart=/bin/theirs\n\n\n# they quote it: %s for mail.\n\n# %s\n" % (T.MARK, T.MARK))
        before = open(p).read()
        rc, o = self.t("up")
        self.assertEqual((rc, open(p).read()), (1, before), o)
        self.assertIn("didn't make", o)
        self.assertEqual(self.log(), "")

    def test_a_link_left_at_the_temp_name_is_not_written_through(self):
        self.ready()
        victim = os.path.join(self.tmp, "victim")
        with open(victim, "w") as fh:
            fh.write("keep\n")
        os.makedirs(os.path.join(self.repo, "local/team"))
        os.symlink(victim, os.path.join(self.repo, T.STATE + ".tmp"))
        self.assertEqual(self.t("up")[0], 0)
        self.assertEqual(open(victim).read(), "keep\n")
        self.assertEqual(len(T.load_ids(self.repo)), 3)

    def test_chrome_is_off_unless_the_config_says_so(self):
        sid = "01234567-89ab-cdef-0123-456789abcdef"
        with mock.patch.object(T, "chrome_ok", lambda: True):
            for begun in (False, True):
                self.assertNotIn("--chrome", T.chat_args("/x/claude", sid, "Main", begun))
                self.assertIn("--chrome", T.chat_args("/x/claude", sid, "Main", begun, chrome=True))
            for cfg, on in ((TEAM, False), (dict(TEAM, chrome=False), False), (dict(TEAM, chrome=True), True)):
                self.write("config/team.json", json.dumps(cfg))
                rc, o = self.t("plan")
                self.assertEqual(rc, 0, o)
                self.assertEqual("--chrome" in o, on, cfg)
                self.assertIn("Chrome: ON" if on else "Chrome: OFF", o)
        with mock.patch.object(T, "chrome_ok", lambda: False):
            self.assertNotIn("--chrome", T.chat_args("/x/claude", sid, "Main", True, chrome=True))
        for bad in ("yes", 1, "true", None, [True]):
            self.write("config/team.json", json.dumps(dict(TEAM, chrome=bad)))
            self.assertEqual(self.t("plan")[0], 1, bad)

    def test_a_running_chat_gets_chrome_only_from_the_setting(self):
        self.ready()
        self.t("up")
        self.begin("mail")
        with open(os.path.join(self.bin, "claude"), "w") as fh:
            fh.write('#!/bin/sh\necho "$@" >> "%s/args"\n' % self.s)
        seen = []
        with mock.patch.object(T, "system", lambda: "linux"), mock.patch.object(T, "chrome_ok", lambda: True):
            for cfg in (TEAM, dict(TEAM, chrome=True)):
                self.write("config/team.json", json.dumps(cfg))
                self.assertEqual(T.cmd_run(T.find_top(), "mail", once=True), 0)
                with open(os.path.join(self.s, "args")) as fh:
                    seen.append("--chrome" in fh.read().split("\n")[-2])
        self.assertEqual(seen, [False, True])


for _c in (TG.Base,):
    del _c
if __name__ == "__main__":
    unittest.main()
