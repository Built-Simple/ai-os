#!/usr/bin/env python3
"""Remote-control health check. Run it every 5 minutes from a user-level systemd timer (install.sh writes one).

For each instance (an env file ~/.config/aios-rc/<name>.env, unit claude-rc@<name>.service) that is ENABLED
(`systemctl --user is-enabled` says "enabled"; a disabled or missing unit is one you turned off on purpose, so it is left
alone and never restarted) it decides:
  dead      the unit is inactive or failed, or it is active but its main process is gone or a zombie   -> RESTART
  starting  the unit is activating / auto-restarting / deactivating (systemd is already on it)          -> report
  crashing  the unit restarted two or more times since the last run (systemd is already restarting it)  -> report
  stopped   the process exists but is stopped (state T): someone or something paused it                 -> report
  no-conn   the process is alive but no process in the unit's cgroup holds an established TCP connection to
            port 443 (the client keeps one open while it is connected)                                  -> report
  ok        alive and connected, or `ss` gave nothing usable (nothing can be proven, so nothing is done)

JOURNAL SILENCE IS NEVER A REASON TO ACT. A healthy client prints almost nothing for many hours (about one line a day),
and a restart kills the turn the session is in the middle of. Silence is logged as a number only.

Only "dead" restarts the unit (reset-failed first), at most once per 15 minutes per instance. Everything else is a report.
You are told (once per instance per day) when a bad state holds for 3 runs in a row (6 for no-conn, because a long-poll can
drop and reopen between two looks). The message says the check did NOT restart it.

It never prints or logs journal text or connection addresses: only counts, states and minutes.

Env:
  AIOS_RC_CONF         env-file folder (default ~/.config/aios-rc)
  AIOS_RC_STATE        state folder (default ~/.local/state/aios-rc)
  AIOS_RC_NOTIFY       a command that gets the message as its last argument, e.g. "notify-send aios-rc" or
                       "/home/me/bin/tell-me". Unset: the message is only printed and logged.
  AIOS_RC_DRYRUN=1     restart and notify nothing; print what would happen
"""
import datetime as dt
import glob
import json
import os
import re
import shlex
import subprocess
import sys

CHECK = "remote-control"
COOLDOWN_MIN = 15
FAIL_WAKE_AFTER = 3
NOCONN_WAKE_AFTER = 6
RESTART_STATES = {"dead"}
PROC = "/proc"
CGROUP_ROOT = "/sys/fs/cgroup"
NAME_OK = re.compile(r"^[A-Za-z0-9_.-]+$")


def conf_dir():
    return os.environ.get("AIOS_RC_CONF") or os.path.expanduser("~/.config/aios-rc")


def state_dir():
    return os.environ.get("AIOS_RC_STATE") or os.path.expanduser("~/.local/state/aios-rc")


def dry():
    return os.environ.get("AIOS_RC_DRYRUN") == "1"


def now():
    return dt.datetime.now(dt.timezone.utc)


def sh(argv, timeout=30):
    """Run a command; never raises. Tests replace this function."""
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return subprocess.CompletedProcess(argv, 127, "", "")


def log(msg):
    line = f"{now():%Y-%m-%dT%H:%M:%SZ} {msg}"
    print(line)
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "check.log"), "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def notify(key, text, st):
    """Tell the owner once per key per day. Returns True if a message went out (or would, in a dry run)."""
    sent = st.setdefault("_notified", {})
    if sent.get(key) == f"{now():%Y-%m-%d}":
        return False
    sent[key] = f"{now():%Y-%m-%d}"
    cmd = os.environ.get("AIOS_RC_NOTIFY", "").strip()
    log(f"{CHECK}: NOTIFY {text}")
    if cmd and not dry():
        sh(shlex.split(cmd) + [text], timeout=60)
    return True


def load_state():
    try:
        with open(os.path.join(state_dir(), "state.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(st):
    if dry():
        return
    os.makedirs(state_dir(), exist_ok=True)
    with open(os.path.join(state_dir(), "state.json"), "w") as f:
        json.dump(st, f)


def instances():
    out = []
    for p in sorted(glob.glob(os.path.join(conf_dir(), "*.env"))):
        n = os.path.basename(p)[:-4]
        if NAME_OK.match(n):
            out.append((n, p))
    return out


def proc_state(pid):
    """One-letter state from /proc/<pid>/stat, or None when the process is gone."""
    if pid <= 0:
        return None
    try:
        raw = open(os.path.join(PROC, str(pid), "stat")).read()
    except OSError:
        return None
    rest = raw.rsplit(")", 1)[-1].split()
    return rest[0] if rest else None


def child_pids(pid):
    out = set()
    for f in glob.glob(os.path.join(PROC, str(pid), "task", "*", "children")):
        try:
            out.update(int(x) for x in open(f).read().split())
        except (OSError, ValueError):
            pass
    return out


def cgroup_pids(cg):
    """Every pid in the unit's cgroup (cgroup v2 cgroup.procs), or None when it cannot be read."""
    if not cg or not cg.startswith("/"):
        return None
    try:
        return {int(x) for x in open(os.path.join(CGROUP_ROOT, cg.lstrip("/"), "cgroup.procs")).read().split()}
    except (OSError, ValueError):
        return None


def is_enabled(unit):
    r = sh(["systemctl", "--user", "is-enabled", unit])
    return (r.stdout or "").strip() == "enabled"


def https_conns(pids):
    """Established TCP connections to port 443 owned by any of pids, from ss -tnp. None if ss gave nothing usable.
    Only pid numbers are parsed; addresses are never kept or printed."""
    r = sh(["ss", "-tnpH", "state", "established", "( dport = :443 )"])
    if getattr(r, "returncode", 1) != 0:
        return None
    n = 0
    for line in (r.stdout or "").splitlines():
        if {int(x) for x in re.findall(r"pid=(\d+),", line)} & pids:
            n += 1
    return n


def unit_info(name):
    unit = f"claude-rc@{name}.service"
    r = sh(["systemctl", "--user", "show", unit, "-p", "ActiveState,SubState,NRestarts,MainPID,Result,ControlGroup"])
    props = dict(l.split("=", 1) for l in (r.stdout or "").splitlines() if "=" in l)
    info = {"unit": unit, "active": props.get("ActiveState", "unknown"), "sub": props.get("SubState", ""),
            "restarts": int(props.get("NRestarts") or 0), "pid": int(props.get("MainPID") or 0),
            "cgroup": props.get("ControlGroup", ""), "silent_min": None}
    j = sh(["journalctl", "--user", "-u", unit, "-n", "1", "-o", "short-unix", "--no-pager", "-q"])
    m = re.match(r"\s*(\d+)\.\d+ ", j.stdout or "")
    if m:  # only the timestamp is read; the line itself is dropped. Informational only, never acted on.
        info["silent_min"] = max(0, int((now().timestamp() - int(m.group(1))) // 60))
    info["pstate"] = proc_state(info["pid"])
    info["conns"] = None
    if info["pstate"] and info["pstate"] not in "Zz":
        pids = cgroup_pids(info["cgroup"])
        if not pids:
            pids = {info["pid"]} | child_pids(info["pid"])
        info["conns"] = https_conns(pids)
    return info


def classify(info, prev_restarts):
    if info["active"] in ("inactive", "failed"):
        return "dead"
    if info["active"] != "active":
        return "starting"  # activating / auto-restart / deactivating: systemd is busy with it already
    if info["pstate"] is None or info["pstate"] in "Zz":
        return "dead"
    if prev_restarts is not None and info["restarts"] - prev_restarts >= 2:
        return "crashing"
    if info["pstate"] in "Tt":
        return "stopped"
    if info["conns"] == 0:
        return "no-conn"
    return "ok"


def restart(unit):
    if dry():
        print(f"WOULD RESTART {unit}")
        return True
    sh(["systemctl", "--user", "reset-failed", unit])
    return sh(["systemctl", "--user", "restart", unit], timeout=60).returncode == 0


def main():
    st = load_state()
    t = now()
    seen = set()
    for name, _path in instances():
        seen.add(name)
        s = st.setdefault(name, {})
        if not is_enabled(f"claude-rc@{name}.service"):
            if s.get("enabled", True):
                log(f"{CHECK}: {name} is not enabled; left alone")
            s.update(enabled=False, bad=0)
            continue
        s["enabled"] = True
        info = unit_info(name)
        state = classify(info, s.get("restarts"))
        s["restarts"] = info["restarts"]
        if state == "ok":
            if s.get("bad"):
                log(f"{CHECK}: {name} is ok again after {s['bad']} bad run(s)")
            s["bad"] = 0
            continue
        s["bad"] = s.get("bad", 0) + 1
        facts = (f"active={info['active']}/{info['sub']}, proc={info['pstate'] or 'gone'}, conns={info['conns']}, "
                 f"restarts={info['restarts']}, silent={info['silent_min']} min, bad run {s['bad']}")
        if state in RESTART_STATES:
            last = s.get("restarted")
            cooled = not last or t - dt.datetime.fromisoformat(last) >= dt.timedelta(minutes=COOLDOWN_MIN)
            did = False
            if cooled:
                did = restart(info["unit"])
                s["restarted"] = t.isoformat(timespec="seconds")
            log(f"{CHECK}: {name} {state} ({facts}); restart {'ok' if did else 'skipped' if not cooled else 'FAILED'}")
        else:
            log(f"{CHECK}: {name} {state} ({facts}); report only, no restart")
        need = NOCONN_WAKE_AFTER if state == "no-conn" else FAIL_WAKE_AFTER
        if s["bad"] >= need:
            why = ("and restarts did not bring it back" if state in RESTART_STATES else
                   "and the check does not restart it, because a restart would kill the session's turn in progress. "
                   "Look before you restart it yourself")
            notify(f"{name}|{t:%Y-%m-%d}",
                   f"Remote-control instance {name} is still {state} after {s['bad']} checks in a row {why}. "
                   f"Look at: journalctl --user -u claude-rc@{name} -n 50, systemctl --user status claude-rc@{name}. "
                   "If Claude needs you to sign in again, that is the cause: sign in, then restart the unit.", st)
    for gone in set(st) - seen - {"_notified"}:
        st.pop(gone)
    save_state(st)
    if not seen:
        log(f"{CHECK}: no instances in {conf_dir()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
