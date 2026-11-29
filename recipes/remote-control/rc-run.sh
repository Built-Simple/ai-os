#!/usr/bin/env bash
# Start one claude remote-control instance from its env file (systemd gives us EnvironmentFile=~/.config/aios-rc/<instance>.env).
#   rc-run.sh <instance>
# Env: RC_NAME  RC_DIR  RC_RESUME_ID  RC_CONTINUE=0|1  RC_PERMISSION_MODE  RC_SETTINGS  RC_CLAUDE
# Which flag to use (check `claude remote-control --help` on your version):
#   --session-id <id>  reattach to ONE named session, within about 4 hours of it stopping. It cannot be combined with --continue or the
#                      spawn flags, so only that flag is passed.
#   --continue         reattach to the session last recorded for RC_DIR, but only within about 4 hours; after that it
#                      exits with an error. If it dies within 30 s, the next start is a FRESH session.
#   neither            a fresh session named RC_NAME, with RC_PERMISSION_MODE / RC_SETTINGS.
# Backoff: if the last run lasted under 120 s the wait doubles (10 s up to 300 s); a longer run resets it.
# RC_DRYRUN=1 prints what would run (ARGS / SLEEP / DIR / MODE) and exits; RC_NOW and RC_STATE_DIR are for tests.
set -u
inst="${1:?usage: rc-run.sh <instance>}"
case "$inst" in *[!A-Za-z0-9_.-]*|"") echo "bad instance name" >&2; exit 64;; esac
state="${RC_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/aios-rc}"
mkdir -p "$state"
now="${RC_NOW:-$(date +%s)}"
claude="${RC_CLAUDE:-claude}"
dir="${RC_DIR:-$HOME}"

# backoff
last_start=0; last_delay=0; fresh_next=0
[ -f "$state/$inst.last" ] && read -r last_start last_delay fresh_next < "$state/$inst.last"
case "$last_start$last_delay$fresh_next" in *[!0-9]*) last_start=0; last_delay=0; fresh_next=0;; esac
delay=0
if [ "$last_start" -gt 0 ]; then
  up=$((now - last_start))
  if [ "$up" -lt 120 ]; then
    delay=$((last_delay == 0 ? 10 : last_delay * 2)); [ "$delay" -gt 300 ] && delay=300
  fi
fi

args=(remote-control)
mode=fresh
if [ -n "${RC_RESUME_ID:-}" ]; then
  args+=(--session-id "$RC_RESUME_ID"); mode=session-id
elif [ "${RC_CONTINUE:-0}" = 1 ] && [ "$fresh_next" != 1 ]; then
  args+=(--continue); mode=continue
  [ -n "${RC_NAME:-}" ] && args+=(--name "$RC_NAME")
else
  [ -n "${RC_NAME:-}" ] && args+=(--name "$RC_NAME")
  [ -n "${RC_PERMISSION_MODE:-}" ] && args+=(--permission-mode "$RC_PERMISSION_MODE")
  [ -n "${RC_SETTINGS:-}" ] && args+=(--settings "$RC_SETTINGS")
fi

if [ "${RC_DRYRUN:-0}" = 1 ]; then
  # a session id is shown as <id> even in a dry run
  show=("${args[@]}"); for i in "${!show[@]}"; do [ -n "${RC_RESUME_ID:-}" ] && [ "${show[$i]}" = "${RC_RESUME_ID:-}" ] && show[$i]="<id>"; done
  echo "ARGS: ${show[*]}"; echo "SLEEP: $delay"; echo "DIR: $dir"; echo "MODE: $mode"; exit 0
fi

cd "$dir" || { echo "rc-run: cannot cd to the instance directory" >&2; exit 78; }
[ "$delay" -gt 0 ] && { echo "rc-run[$inst]: previous run was short; waiting ${delay}s"; sleep "$delay"; }
echo "$(date +%s) $delay 0" > "$state/$inst.last"
echo "rc-run[$inst]: starting ($mode)"
start=$(date +%s)
"$claude" "${args[@]}"; rc=$?
ran=$(( $(date +%s) - start ))
# --continue that died at once means nothing is recorded for this directory: start fresh next time
if [ "$mode" = continue ] && [ "$rc" -ne 0 ] && [ "$ran" -lt 30 ]; then
  echo "$(date +%s) $delay 1" > "$state/$inst.last"
  echo "rc-run[$inst]: --continue failed at once; next start is a fresh session"
fi
echo "rc-run[$inst]: exited with status $rc after ${ran}s"
exit "$rc"
