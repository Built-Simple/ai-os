"""Tests for recipes/remote-control: rc-run.sh (flags, backoff), check_remote_control.py, aios-rescue, the unit,
install.sh and the macOS plist. Everything is a stand-in: no systemd, no ss, no claude, no network, no sign-in.
Run: tools/run-tests"""
import datetime as dt
import importlib.machinery
import importlib.util
import io
import os
import plistlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_remote_control as c  # noqa: E402

_l = importlib.machinery.SourceFileLoader("aios_rescue", os.path.join(HERE, "aios-rescue"))
_s = importlib.util.spec_from_loader("aios_rescue", _l)
rescue = importlib.util.module_from_spec(_s)
_l.exec_module(rescue)

T0 = dt.datetime(2026, 11, 28, 12, 0, tzinfo=dt.timezone.utc)


def run_sh(inst, env, state, now=1000):
    e = {"PATH": os.environ["PATH"], "HOME": "/home/x", "RC_DRYRUN": "1", "RC_STATE_DIR": state, "RC_NOW": str(now)}
    e.update(env)
    r = subprocess.run([os.path.join(HERE, "rc-run.sh"), inst], capture_output=True, text=True, env=e)
    out = dict(l.split(": ", 1) for l in r.stdout.splitlines() if ": " in l)
    return r.returncode, out


class RcRun(unittest.TestCase):
    def setUp(self):
        self.st = tempfile.mkdtemp()

    def test_resume_id_only_flag_and_hidden(self):
        rc, o = run_sh("w", {"RC_RESUME_ID": "abc123SECRETISH", "RC_NAME": "w", "RC_PERMISSION_MODE": "plan"}, self.st)
        self.assertEqual(rc, 0)
        self.assertEqual(o["ARGS"], "remote-control --session-id <id>")
        self.assertNotIn("SECRETISH", o["ARGS"])

    def test_fresh_has_name_mode_settings(self):
        _, o = run_sh("w", {"RC_NAME": "w", "RC_PERMISSION_MODE": "plan", "RC_SETTINGS": "/tmp/x.json", "RC_DIR": "/srv"}, self.st)
        self.assertEqual(o["ARGS"], "remote-control --name w --permission-mode plan --settings /tmp/x.json")
        self.assertEqual((o["DIR"], o["MODE"]), ("/srv", "fresh"))

    def test_continue_then_fresh_fallback(self):
        _, o = run_sh("w", {"RC_NAME": "w", "RC_CONTINUE": "1"}, self.st)
        self.assertIn("--continue", o["ARGS"])
        open(os.path.join(self.st, "w.last"), "w").write("990 0 1\n")
        _, o = run_sh("w", {"RC_NAME": "w", "RC_CONTINUE": "1"}, self.st)
        self.assertNotIn("--continue", o["ARGS"])

    def test_resume_id_wins_over_continue(self):
        _, o = run_sh("w", {"RC_RESUME_ID": "x1", "RC_CONTINUE": "1"}, self.st)
        self.assertEqual(o["MODE"], "session-id")

    def test_backoff_doubles_caps_and_resets(self):
        f = os.path.join(self.st, "w.last")
        for line, want in (("990 0 0", "10"), ("990 10 0", "20"), ("990 200 0", "300"), ("100 300 0", "0")):
            open(f, "w").write(line + "\n")
            self.assertEqual(run_sh("w", {}, self.st)[1]["SLEEP"], want)

    def test_rejects_bad_instance_name(self):
        self.assertEqual(run_sh("a;b", {}, self.st)[0], 64)

    def test_garbage_state_file_is_ignored(self):
        open(os.path.join(self.st, "w.last"), "w").write("$(touch /tmp/x) 1 2\n")
        rc, o = run_sh("w", {}, self.st)
        self.assertEqual((rc, o["SLEEP"]), (0, "0"))

    def test_real_run_with_fake_claude_writes_state_and_exit_code(self):
        d = tempfile.mkdtemp()
        fake = os.path.join(d, "fakeclaude")
        open(fake, "w").write('#!/bin/sh\necho "args: $*" > "$FAKE_OUT"\nexit 3\n')
        os.chmod(fake, 0o755)
        out = os.path.join(d, "out")
        e = {"PATH": os.environ["PATH"], "HOME": d, "RC_STATE_DIR": self.st, "RC_CLAUDE": fake, "RC_DIR": d,
             "RC_NAME": "w", "FAKE_OUT": out}
        r = subprocess.run([os.path.join(HERE, "rc-run.sh"), "w"], capture_output=True, text=True, env=e)
        self.assertEqual(r.returncode, 3)
        self.assertTrue(open(out).read().startswith("args: remote-control --name w"))
        self.assertIn("exited with status 3", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.st, "w.last")))

    def test_short_continue_failure_marks_fresh_next(self):
        d = tempfile.mkdtemp()
        fake = os.path.join(d, "fakeclaude")
        open(fake, "w").write("#!/bin/sh\nexit 1\n")
        os.chmod(fake, 0o755)
        e = {"PATH": os.environ["PATH"], "HOME": d, "RC_STATE_DIR": self.st, "RC_CLAUDE": fake, "RC_DIR": d, "RC_CONTINUE": "1"}
        r = subprocess.run([os.path.join(HERE, "rc-run.sh"), "w"], capture_output=True, text=True, env=e)
        self.assertIn("next start is a fresh session", r.stdout)
        self.assertEqual(open(os.path.join(self.st, "w.last")).read().split()[2], "1")


class Files(unittest.TestCase):
    def test_unit_is_user_level_and_restarts(self):
        t = open(os.path.join(HERE, "claude-rc@.service")).read()
        for need in ("Restart=always", "After=network-online.target", "Wants=network-online.target", "StartLimitIntervalSec=0",
                     "EnvironmentFile=%h/.config/aios-rc/%i.env", "ExecStart=%h/.local/share/aios-rc/rc-run.sh %i",
                     "WantedBy=default.target"):
            self.assertIn(need, t)
        self.assertNotRegex(t, r"(?m)^User=")
        self.assertNotIn("multi-user.target", t)
        self.assertNotRegex(t, r"StandardOutput=file|StandardOutput=null")

    def test_example_env_has_no_real_ids(self):
        t = open(os.path.join(HERE, "env.example")).read()
        self.assertIn("# RC_RESUME_ID=\n", t)
        self.assertNotRegex(t, r"RC_RESUME_ID=\S")

    def test_plist_parses_and_keeps_alive(self):
        with open(os.path.join(HERE, "claude-rc.plist.example"), "rb") as f:
            p = plistlib.load(f)
        self.assertIs(p["KeepAlive"], True)
        self.assertIs(p["RunAtLoad"], True)
        self.assertTrue(p["ProgramArguments"][0].endswith("rc-run.sh"))

    def test_scripts_are_executable(self):
        for n in ("rc-run.sh", "aios-rescue", "check_remote_control.py", "install.sh"):
            self.assertTrue(os.stat(os.path.join(HERE, n)).st_mode & stat.S_IXUSR, n)

    def test_install_into_temp_dirs_enables_nothing(self):
        d = tempfile.mkdtemp()
        e = {"PATH": os.environ["PATH"], "HOME": d, "AIOS_RC_NO_SYSTEMCTL": "1", "AIOS_RC_BIN": d + "/bin",
             "AIOS_RC_UNITS": d + "/units", "AIOS_RC_CONF": d + "/conf"}
        r = subprocess.run(["bash", os.path.join(HERE, "install.sh")], capture_output=True, text=True, env=e)
        self.assertEqual(r.returncode, 0, r.stderr)
        for f in ("bin/rc-run.sh", "bin/aios-rescue", "units/claude-rc@.service", "units/aios-rc-check.timer",
                  "units/aios-rc-check.service"):
            self.assertTrue(os.path.exists(os.path.join(d, f)), f)
        self.assertEqual(stat.S_IMODE(os.stat(d + "/conf").st_mode), 0o700)
        self.assertEqual(os.listdir(d + "/conf"), [])


class FakeSystem:
    """Stands in for check.sh: `systemctl --user ...`, journalctl, ss, and the notifier. units: name -> dict(active,
    sub, restarts, pid, conns, gc_conns, ss_rc, enabled, last_ts, cgroup, restart_rc). Records every call."""

    def __init__(self, units):
        self.units = units
        self.calls = []

    def __call__(self, cmd, timeout=30):
        self.calls.append(list(cmd))
        if cmd[0] == "notifier":
            return SimpleNamespace(returncode=0, stdout="")
        if cmd[0] == "ss":
            lines, rc = [], 0
            for u in self.units.values():
                rc = max(rc, u.get("ss_rc", 0))
                for i in range(u.get("conns", 0)):
                    lines.append(f"0 0 10.0.0.7:4{i}000 203.0.113.10:443 users:((\"claude\",pid={u['pid'] + 1},fd={10 + i}))")
                for i in range(u.get("gc_conns", 0)):
                    lines.append(f"0 0 10.0.0.7:6{i}000 203.0.113.10:443 users:((\"node\",pid={u['pid'] + 2},fd=9))")
            lines.append("0 0 10.0.0.7:5000 198.51.100.4:443 users:((\"curl\",pid=999999,fd=3))")  # someone else's
            return SimpleNamespace(returncode=rc, stdout="\n".join(lines) + "\n")
        if cmd[0] == "journalctl":
            u = self.units.get(cmd[cmd.index("-u") + 1].replace("claude-rc@", "").replace(".service", ""), {})
            ts = u.get("last_ts")
            return SimpleNamespace(returncode=0, stdout=f"{int(ts)}.123456 host claude-rc[1]: TOKEN=abc123secret\n" if ts else "")
        assert cmd[:2] == ["systemctl", "--user"], cmd
        verb = cmd[2]
        name = cmd[3].replace("claude-rc@", "").replace(".service", "")
        u = self.units.get(name, {})
        if verb == "is-enabled":
            return SimpleNamespace(returncode=0, stdout=u.get("enabled", "enabled") + "\n")
        if verb == "show":
            return SimpleNamespace(returncode=0, stdout=f"ActiveState={u['active']}\nSubState={u.get('sub', 'running')}\n"
                                   f"NRestarts={u['restarts']}\nMainPID={u.get('pid', 0)}\nResult=success\n"
                                   f"ControlGroup={u.get('cgroup', '')}\n")
        return SimpleNamespace(returncode=u.get("restart_rc", 0), stdout="")


class Check(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, "conf"))
        self.saved_env = dict(os.environ)
        os.environ["AIOS_RC_CONF"] = os.path.join(self.d, "conf")
        os.environ["AIOS_RC_STATE"] = os.path.join(self.d, "state")
        os.environ["AIOS_RC_NOTIFY"] = "notifier --to owner"
        os.environ.pop("AIOS_RC_DRYRUN", None)
        self.saved = (c.PROC, c.CGROUP_ROOT, c.now, c.sh)
        c.PROC = os.path.join(self.d, "proc")
        c.CGROUP_ROOT = os.path.join(self.d, "cgroup")
        self.clock = T0
        c.now = lambda: self.clock

    def tearDown(self):
        c.PROC, c.CGROUP_ROOT, c.now, c.sh = self.saved
        os.environ.clear()
        os.environ.update(self.saved_env)

    def env(self, name, body="RC_NAME=x\n"):
        open(os.path.join(self.d, "conf", name + ".env"), "w").write(body)

    def system(self, **units):
        """pstate: one-letter state of MainPID (default S) or None for 'no such process'. The client is the main pid's
        child (pid + 1) and holds `conns` connections to 443 (default 1)."""
        shutil.rmtree(c.PROC, ignore_errors=True)
        for n, u in units.items():
            u.setdefault("pid", 1000 + 10 * len(n))
            u.setdefault("conns", 1)
            pst = u.get("pstate", "S")
            if pst is None:
                continue
            d = os.path.join(c.PROC, str(u["pid"]))
            os.makedirs(os.path.join(d, "task", str(u["pid"])), exist_ok=True)
            open(os.path.join(d, "stat"), "w").write(f"{u['pid']} (rc-run.sh) {pst} 1 2 3\n")
            open(os.path.join(d, "task", str(u["pid"]), "children"), "w").write(f"{u['pid'] + 1} ")
            if u.get("cgroup"):
                cgd = os.path.join(c.CGROUP_ROOT, u["cgroup"].lstrip("/"))
                os.makedirs(cgd, exist_ok=True)
                open(os.path.join(cgd, "cgroup.procs"), "w").write(f"{u['pid']}\n{u['pid'] + 1}\n{u['pid'] + 2}\n")
        c.sh = FakeSystem(units)
        return c.sh

    def run_check(self, advance_min=5):
        self.clock += dt.timedelta(minutes=advance_min)
        buf = io.StringIO()
        with redirect_stdout(buf):
            c.main()
        return buf.getvalue()

    def ago(self, m):
        return (self.clock - dt.timedelta(minutes=m)).timestamp()

    def restarts(self, s):
        return [x for x in s.calls if x[2:3] == ["restart"]]

    def notes(self, s):
        return [x for x in s.calls if x[0] == "notifier"]

    def dead(self):
        return self.system(gm=dict(active="failed", restarts=0, pstate=None, pid=0))

    def test_healthy_does_nothing(self):
        self.env("gm")
        s = self.system(gm=dict(active="active", restarts=0, last_ts=self.ago(1)))
        self.run_check()
        self.assertFalse(self.restarts(s) or self.notes(s))

    def test_long_silence_is_never_a_restart(self):
        # a healthy client can print one line in ~25 hours: silence must never restart or notify
        self.env("gm", "RC_NAME=x\nRC_HUNG_MIN=20\n")
        for _ in range(12):
            s = self.system(gm=dict(active="active", restarts=0, last_ts=self.ago(25 * 60)))
            self.run_check()
            self.assertFalse(self.restarts(s) or self.notes(s))
        self.assertNotIn("restart", open(os.path.join(self.d, "state", "check.log")).read() if
                         os.path.exists(os.path.join(self.d, "state", "check.log")) else "")

    def test_dead_unit_restarted_with_reset_failed_and_no_notice(self):
        self.env("gm")
        s = self.dead()
        self.run_check()
        self.assertEqual(len(self.restarts(s)), 1)
        self.assertIn(["systemctl", "--user", "reset-failed", "claude-rc@gm.service"], s.calls)
        self.assertFalse(self.notes(s))

    def test_inactive_gone_process_and_zombie_are_restarted(self):
        for kw in (dict(active="inactive", pstate=None, pid=0), dict(active="active", pstate=None), dict(active="active", pstate="Z")):
            shutil.rmtree(os.path.join(self.d, "state"), ignore_errors=True)
            self.env("gm")
            s = self.system(gm=dict(restarts=0, **kw))
            self.run_check()
            self.assertEqual(len(self.restarts(s)), 1, kw)

    def test_activating_is_left_to_systemd(self):
        self.env("gm")
        s = self.system(gm=dict(active="activating", sub="auto-restart", restarts=1, pstate=None, pid=0))
        self.run_check()
        self.assertFalse(self.restarts(s))
        self.assertIn("starting", open(os.path.join(self.d, "state", "check.log")).read())

    def test_no_connection_reports_only_and_notifies_after_six(self):
        self.env("gm")
        for _ in range(5):
            s = self.system(gm=dict(active="active", restarts=0, conns=0))
            self.run_check()
            self.assertFalse(self.restarts(s))
        self.assertFalse(self.notes(s))
        s = self.system(gm=dict(active="active", restarts=0, conns=0))
        self.run_check()
        self.assertFalse(self.restarts(s))
        self.assertEqual(len(self.notes(s)), 1)
        self.assertIn("no-conn", self.notes(s)[0][-1])
        self.assertIn("does not restart", self.notes(s)[0][-1])
        self.assertEqual(self.notes(s)[0][:3], ["notifier", "--to", "owner"])

    def test_grandchild_connection_counts_via_cgroup(self):
        self.env("gm")
        s = self.system(gm=dict(active="active", restarts=0, conns=0, gc_conns=1, cgroup="/user.slice/gm"))
        self.run_check()
        self.assertNotIn("no-conn", open(os.path.join(self.d, "state", "check.log")).read()
                         if os.path.exists(os.path.join(self.d, "state", "check.log")) else "")

    def test_other_processes_connections_do_not_count(self):
        self.env("gm")
        self.system(gm=dict(active="active", restarts=0, conns=0))
        self.run_check()
        self.assertIn("no-conn", open(os.path.join(self.d, "state", "check.log")).read())

    def test_ss_unavailable_is_not_bad(self):
        self.env("gm")
        s = self.system(gm=dict(active="active", restarts=0, conns=0, ss_rc=1))
        self.run_check()
        self.assertFalse(self.restarts(s))
        self.assertFalse(os.path.exists(os.path.join(self.d, "state", "check.log")))

    def test_stopped_process_reports_then_notifies_after_three(self):
        self.env("gm")
        for _ in range(3):
            s = self.system(gm=dict(active="active", restarts=0, pstate="T"))
            self.run_check()
            self.assertFalse(self.restarts(s))
        self.assertEqual(len(self.notes(s)), 1)
        self.assertIn("stopped", self.notes(s)[0][-1])

    def test_crash_loop_reported_not_restarted(self):
        self.env("gm")
        self.system(gm=dict(active="active", restarts=1))
        self.run_check()
        s = self.system(gm=dict(active="active", restarts=4))
        self.run_check()
        self.assertFalse(self.restarts(s))
        self.assertIn("crashing", open(os.path.join(self.d, "state", "check.log")).read())

    def test_disabled_unit_is_left_alone(self):
        self.env("gm")
        s = self.system(gm=dict(active="inactive", restarts=0, pstate=None, pid=0, enabled="disabled"))
        for _ in range(4):
            self.run_check()
        self.assertFalse(self.restarts(s) or self.notes(s))
        self.assertEqual(open(os.path.join(self.d, "state", "check.log")).read().count("not enabled"), 1)

    def test_notice_only_after_three_bad_runs_and_once_a_day(self):
        self.env("gm")
        s = self.dead()
        self.run_check(); self.run_check()
        self.assertFalse(self.notes(s))
        self.run_check()
        self.assertEqual(len(self.notes(s)), 1)
        self.assertIn("restarts did not", self.notes(s)[0][-1])
        self.run_check(); self.run_check()
        self.assertEqual(len(self.notes(s)), 1)  # same day: not again

    def test_recovery_resets_count(self):
        self.env("gm")
        self.dead(); self.run_check(); self.run_check()
        s = self.system(gm=dict(active="active", restarts=0))
        self.run_check()
        self.dead(); self.run_check(); s = self.dead(); self.run_check()
        self.assertFalse(self.notes(s))

    def test_restart_cooldown(self):
        self.env("gm")
        s = self.dead()
        counts = []
        for m in (5, 5, 15):
            before = len(self.restarts(s))
            self.run_check(m)
            counts.append(len(self.restarts(s)) - before)
        self.assertEqual(counts, [1, 0, 1])

    def test_dry_run_changes_nothing(self):
        os.environ["AIOS_RC_DRYRUN"] = "1"
        self.env("gm")
        s = self.dead()
        out = self.run_check()
        self.assertFalse(self.restarts(s))
        self.assertFalse(os.path.exists(os.path.join(self.d, "state", "state.json")))
        self.assertIn("claude-rc@gm", out)

    def test_never_leaks_journal_text_env_values_or_addresses(self):
        self.env("gm", "RC_NAME=x\nRC_RESUME_ID=hiddenvalue123456\n")
        s = self.system(gm=dict(active="failed", restarts=0, last_ts=self.ago(1), pstate=None, pid=0))
        out = ""
        for _ in range(3):
            out += self.run_check()
        text = out + open(os.path.join(self.d, "state", "check.log")).read() + " ".join(" ".join(x) for x in self.notes(s))
        for bad in ("abc123secret", "TOKEN", "hiddenvalue", "203.0.113", "10.0.0.7"):
            self.assertNotIn(bad, text)

    def test_no_instances_logged(self):
        self.system()
        self.assertIn("no instances", self.run_check())

    def test_ignores_odd_file_names(self):
        self.env("good")
        open(os.path.join(self.d, "conf", "bad name;x.env"), "w").write("x")
        self.assertEqual([n for n, _ in c.instances()], ["good"])


class FakeRunner:
    def __init__(self, apply, active="active\n"):
        self.apply, self.calls, self.active = apply, [], active

    def run(self, argv, read=False):
        self.calls.append(list(argv))
        return SimpleNamespace(returncode=0, stdout=self.active if "is-active" in argv else "")


class Rescue(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.saved = os.environ.get("AIOS_RC_CONF")
        os.environ["AIOS_RC_CONF"] = os.path.join(self.d, "conf")

    def tearDown(self):
        if self.saved is None:
            os.environ.pop("AIOS_RC_CONF", None)
        else:
            os.environ["AIOS_RC_CONF"] = self.saved

    def call(self, *argv, active="active\n"):
        rn = FakeRunner("--apply" in argv, active)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rescue.main(list(argv), runner=rn)
        return rn, buf.getvalue()

    def test_setup_dry_run_writes_nothing(self):
        _, out = self.call("setup", "--dir", self.d + "/r")
        self.assertIn("DRY-RUN", out)
        self.assertFalse(os.path.exists(self.d + "/r"))
        self.assertFalse(os.path.exists(self.d + "/conf"))

    def test_setup_apply_writes_private_env_and_note(self):
        self.call("setup", "--dir", self.d + "/r", "--repo", "/srv/project", "--apply")
        envf = self.d + "/conf/rescue.env"
        self.assertEqual(stat.S_IMODE(os.stat(envf).st_mode), 0o600)
        t = open(envf).read()
        self.assertIn("RC_NAME=rescue", t)
        self.assertIn(f"RC_DIR={self.d}/r", t)
        self.assertNotIn("RC_RESUME_ID", t)
        note = open(self.d + "/r/CLAUDE.md").read()
        self.assertIn("/srv/project", note)
        self.assertIn("wait for the owner", note)

    def test_setup_rejects_unsafe_paths(self):
        for bad in ("/srv/a b", "/srv/a;rm", "/srv/$(x)"):
            with self.assertRaises(SystemExit):
                self.call("setup", "--dir", self.d + "/r", "--repo", bad)

    def test_start_uses_user_unit_and_is_dry_by_default(self):
        rn, out = self.call("start")
        self.assertEqual(rn.calls, [["systemctl", "--user", "enable", "--now", "claude-rc@rescue"]])
        self.assertIn("\"rescue\"", out)

    def test_start_apply_needs_setup_first(self):
        with self.assertRaises(SystemExit):
            self.call("start", "--apply")

    def test_status_and_stop(self):
        _, out = self.call("status", active="inactive\n")
        self.assertIn("claude-rc@rescue is inactive", out)
        rn, _ = self.call("stop")
        self.assertEqual(rn.calls, [["systemctl", "--user", "disable", "--now", "claude-rc@rescue"]])

    def test_no_ssh_or_keys_anywhere(self):
        src = open(os.path.join(HERE, "aios-rescue")).read()
        self.assertNotIn("ssh-keygen", src)
        self.assertNotIn("authorized_keys", src.split('"""')[2])


if __name__ == "__main__":
    unittest.main()
