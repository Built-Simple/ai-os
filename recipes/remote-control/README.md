# Recipe: Claude Code that comes back after a restart, with a rescue session

**What it does.** `claude remote-control` lets you drive a Claude Code session running on your own computer from claude.ai/code
or the Claude app, from a laptop or a phone, anywhere. By itself it stops when the process crashes, the computer reboots or
the connection drops. This recipe adds three things:

1. **A user-level systemd unit (Linux)** that starts the session and starts it again after a crash or a reboot. It runs as
   you, with your own Claude sign-in, and needs no root.
2. **A health check** (every 5 minutes) that restarts a session **only when its process is dead**, and **never because it
   has been quiet**. A healthy session can print one line a day, and a restart kills the turn it is in the middle of. Every
   other problem (crash loop, paused process, no connection) is reported to you, not auto-fixed.
3. **A rescue session**: a second session in its own folder, named `rescue`, that you open from your phone when the main one
   is broken, so you can ask it to look and help fix things.

> **Status: tested with stand-ins on Linux; macOS untested.** The 40 tests in this folder run the real scripts against fakes
> (a fake `claude`, a fake `systemctl`, `ss` and `journalctl`, a fake `/proc`). We have not run this exact user-level version
> against a real systemd on a fresh machine or a real Claude sign-in as part of this recipe, so run the checks in
> "Prove it works" before you rely on it. The macOS file is written from launchd's documentation and has never run on a Mac.

| | |
|---|---|
| **Time** | About 30 minutes |
| **Money** | No extra charge from this recipe. Check your own plan for whether remote control is included. |
| **Needs** | Linux with systemd (user services), `python3`, `bash`, `ss` (from iproute2), Claude Code installed and signed in |
| **Tier** | **Set-and-forget**: once it is set up it needs nothing from you, except signing in again if your Claude sign-in expires |

## The sign-in step (you do this yourself)

You sign in to Claude Code on the machine, once, in a terminal: run `claude`, and follow the sign-in it shows you in your own
browser. Do it **as the same user** that will run the service, and check that `claude remote-control --help` works. Your agent
and these scripts never see the sign-in, never ask for it, and nothing here stores it. If it ever expires, every instance
fails until you sign in again, and the health check will tell you (see "Failure modes").

## Set it up

1. **Install the files:** `bash recipes/remote-control/install.sh`. It copies the scripts to `~/.local/share/aios-rc`, the unit
   to `~/.config/systemd/user`, and writes the health check's service and timer. It starts nothing.
2. **Write one env file per session**, `~/.config/aios-rc/<name>.env`, from `env.example`: a name, the folder it works in, and
   how to start (below). `chmod 600` it and keep it out of git.
3. **Start it:** `systemctl --user enable --now claude-rc@<name>`. Then, once, `loginctl enable-linger "$USER"` so it also
   starts at boot, before you log in.
4. **Turn on the check:** `bash recipes/remote-control/install.sh --enable-check`. To be told when it needs you, set
   `AIOS_RC_NOTIFY` to a command that takes the message as its last argument (an email script, a chat webhook script,
   `notify-send aios-rc`). Put it in the timer's service with `systemctl --user edit aios-rc-check.service`
   (`[Service]` then `Environment=AIOS_RC_NOTIFY=...`). Without it the message is only written to
   `~/.local/state/aios-rc/check.log`.
5. **The rescue session:** `aios-rescue setup --apply` then `aios-rescue start --apply` (from `~/.local/share/aios-rc`).
   Both are dry runs without `--apply`.

One folder can host only one client, so give each session its own folder.

### Which start mode (from `claude remote-control --help`; check yours)

- `RC_RESUME_ID=<id>`: reattaches to **one named session**, but **only within about 4 hours of it stopping** (Anthropic's remote-control page, read 2026-11-28; we had written "whatever its age", which was wrong). It cannot be
  combined with the other flags, so the session keeps its own name and permission mode. Treat the id like a private note:
  not in git, not in chat.
- `RC_CONTINUE=1`: reattaches to the session last recorded for that folder, but **only within about 4 hours**, then errors.
  After a long outage a service would loop on that error, so `rc-run.sh` starts a fresh session after a `--continue` that dies
  in under 30 seconds. Use it for throwaway work sessions.
- Neither: a fresh session named `RC_NAME`, with `RC_PERMISSION_MODE` and `RC_SETTINGS`.

After a crash the unit waits 10 seconds, then doubles the wait (up to 5 minutes) while runs keep dying within 2 minutes, so a
broken sign-in does not hammer the login service. A run that lasts resets it.

## How the health check decides

Only units that `systemctl --user is-enabled` calls `enabled` are looked at: a unit you disabled stays down.

| State | Test | What it does |
|---|---|---|
| dead | unit `inactive` or `failed`, or `active` with its main process gone or a zombie | `reset-failed`, restart (at most once per 15 min) |
| starting | systemd is already restarting it | report |
| crashing | restart count grew by 2 or more since the last run | report |
| stopped | the process is paused (`T`) | report |
| no-conn | alive, but nothing in the unit's cgroup holds an established connection to port 443 (`ss -tnp`) | report |
| ok | alive and connected, or `ss` gave nothing usable (nothing can be proven, so nothing is done) | none |

You are told once per instance per day after 3 bad runs in a row (6 for no-conn, since a long-poll can drop and reopen
between two looks). The message says the check did **not** restart it. The check logs counts and states only: never journal
text, addresses or the values in your env files. `AIOS_RC_DRYRUN=1 python3 ~/.local/share/aios-rc/check_remote_control.py`
prints what it would do and changes nothing.

## Rescue: fixing a broken main session from your phone

The always-on `rescue` session is the simple way: it is another instance of the same unit, in its own folder
(`~/aios-rescue` by default) with a note telling it to look first and wait for you before changing anything. When the main
session breaks, open the Claude app, pick `rescue`, and say what is wrong. It can only help while the machine is up and the
Claude sign-in is valid.

- **It gets only its own folder.** `--repo PATH` just names your project in its note. Nothing is mounted, no keys or SSH are
  set up. Because it runs as you, it can still read what you can: treat access to it like access to your account.
- **On demand:** `aios-rescue start --apply` from any shell on the machine (an SSH app on a phone works) starts it;
  `aios-rescue stop --apply` stops it.
- **Survives a dead machine or network?** No. For that, run the same recipe on a second machine you own (a spare laptop or a
  small cloud server of about $5 a month) with its own sign-in, and use that as the rescue.

## Prove it works

1. `systemctl --user is-active claude-rc@<name>` says `active`, and the session shows in claude.ai/code or the app within a minute.
2. Kill it: `kill $(systemctl --user show -p MainPID --value claude-rc@<name>)`. It is back in about 10 seconds.
3. Stop it by hand (`systemctl --user stop claude-rc@<name>`): within 5 to 10 minutes the check restarts it (see `check.log`).
4. Reboot, and see that it is back (needs `enable-linger`).
5. From your phone, open `rescue` and ask it for the hostname. Do this monthly.
6. Run the tests: `tools/run-tests` (40 tests, no systemd or sign-in needed).

## Free forever, and swap-ins

- **Free forever:** everything here is a few small scripts and systemd; no service to pay for, no account besides your Claude
  plan. Cost only appears if you add a second machine for the rescue.
- **Swap in a different supervisor:** `runit`, `supervisord`, or a `while true; do claude remote-control ...; sleep 30; done`
  in `tmux`. All work, but you lose the reboot start, the backoff and the logs unless you rebuild them; the health check
  expects systemd.
- **Swap in a different notifier:** `AIOS_RC_NOTIFY` takes any command: email, a chat webhook, a phone push service.
- **Swap in a different rescue:** a second machine, a container or a small VM instead of a second folder. Same unit, its
  own sign-in.
- **Not a remote-control user?** The same unit and check work for any long-running agent process: change `ExecStart` in
  `rc-run.sh` and the connection test.

## macOS (untested)

`claude-rc.plist.example` is a launchd agent with `KeepAlive` and `RunAtLoad`, which gives the same "comes back after a
crash, starts when you log in" behaviour. **We have not run it on a Mac.** Replace the `YOURNAME` and path values, put the
values from `env.example` in its `EnvironmentVariables`, and load it with the `launchctl bootstrap` line at the top of the
file. There is no health check or rescue helper for macOS: `ss` and `/proc` do not exist there, so the check would need to be
rewritten (`launchctl print`, `lsof -i`). A LaunchAgent only runs while you are logged in. Windows: not covered.

## Failure modes

- **Sign-in expired.** Every instance restarts forever and fails; you get a message after 15 minutes. Sign in again as the
  same user, then `systemctl --user restart claude-rc@<name>`. The rescue shares that sign-in on the same machine.
- **`--continue` and `RC_RESUME_ID` after an outage of more than about 4 hours** don't bring the session back. With `RC_CONTINUE=1` the wrapper falls back to a fresh session; with `RC_RESUME_ID` it keeps retrying, so take that line out of the env file.
- **Two clients for one session** (an old hand-made loop and the unit both running): stop the old one first.
- **Swapping the session you are typing in** ends your own turn. Do it from the rescue session or a plain terminal.
- **Restarting on silence** is the mistake the check is built to avoid: only a dead process restarts.
- **No boot start:** you forgot `loginctl enable-linger "$USER"`.
- **Secrets:** env files hold paths and maybe a session id, not passwords. Keep them mode 600 and out of git. Never paste
  a sign-in or a token into a chat or a log.

## Files

| File | What it is |
|---|---|
| `claude-rc@.service` | the systemd user unit template |
| `rc-run.sh` | what the unit runs: flags from the env file, plus the backoff |
| `env.example` | the per-session env file |
| `check_remote_control.py` | the health check |
| `aios-rescue` | set up, start, stop the rescue session |
| `install.sh` | copies the files for your user; enables nothing unless asked |
| `claude-rc.plist.example` | macOS launchd equivalent, **untested** |
| `test_remote_control.py` | 40 tests with fakes |
