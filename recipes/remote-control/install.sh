#!/usr/bin/env bash
# Install the remote-control recipe for YOUR user (no root). It never starts, stops or restarts a running instance.
#   install.sh                 copy files, write the check's service + timer, daemon-reload. Nothing is enabled.
#   install.sh --enable-check  also enable the health-check timer
# Afterwards: write ~/.config/aios-rc/<name>.env from env.example, then `systemctl --user enable --now claude-rc@<name>`.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
BIN="${AIOS_RC_BIN:-$HOME/.local/share/aios-rc}"
UNITS="${AIOS_RC_UNITS:-$HOME/.config/systemd/user}"
CONF="${AIOS_RC_CONF:-$HOME/.config/aios-rc}"
install -d -m 755 "$BIN" "$UNITS"
install -d -m 700 "$CONF"
install -m 755 "$SRC/rc-run.sh" "$SRC/aios-rescue" "$SRC/check_remote_control.py" "$BIN"/
install -m 644 "$SRC/env.example" "$BIN"/
install -m 644 "$SRC/claude-rc@.service" "$UNITS/claude-rc@.service"
cat > "$UNITS/aios-rc-check.service" <<UNIT
[Unit]
Description=aios remote-control health check (restart a dead claude-rc unit, report other trouble)
[Service]
Type=oneshot
ExecStart=/usr/bin/env python3 $BIN/check_remote_control.py
TimeoutStartSec=5min
UNIT
cat > "$UNITS/aios-rc-check.timer" <<'UNIT'
[Unit]
Description=aios remote-control health check every 5 minutes
[Timer]
OnCalendar=*:0/5
Persistent=false
[Install]
WantedBy=timers.target
UNIT
if [ "${AIOS_RC_NO_SYSTEMCTL:-0}" != 1 ]; then
  systemctl --user daemon-reload
  if [ "${1:-}" = "--enable-check" ]; then systemctl --user enable --now aios-rc-check.timer; fi
fi
echo "installed in $BIN. Next: copy $BIN/env.example to $CONF/<name>.env, edit it, chmod 600, then"
echo "  systemctl --user enable --now claude-rc@<name>   and once:  loginctl enable-linger \"\$USER\""
