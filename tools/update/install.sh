#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Install the BirdBox updater: checks main on GitHub every hour and, when there's
# something new, pulls it, re-runs any setup scripts that changed and restarts the
# app. Switch it off and on with "Update automatically" on the debug page.
#
#   sudo sh tools/update/install.sh               install (or update) and run a first check
#   sudo sh tools/update/install.sh --uninstall   remove it again
#
# What it adds, all removed with --uninstall:
# - /etc/systemd/system/birdbox-update.service: runs tools/update/birdbox_update.py
#   once, as root (it runs git and arduino-app-cli as the app folder's owner, and
#   setup scripts like tools/wifi/install.sh as root).
# - /etc/systemd/system/birdbox-update.timer: runs it hourly, and 5 minutes after boot.
# - /etc/systemd/system/birdbox-update.path: runs it when the debug page's
#   "Check now" creates data/update-now.
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "Run it with sudo: sudo sh $0 $*" >&2
    exit 1
fi

HERE=$(cd "$(dirname "$0")" && pwd)
APP_DIR=$(cd "$HERE/../.." && pwd)
UNIT=/etc/systemd/system/birdbox-update.service
TIMER=/etc/systemd/system/birdbox-update.timer
PATHU=/etc/systemd/system/birdbox-update.path

if [ "${1:-}" = "--uninstall" ]; then
    systemctl disable --now birdbox-update.timer birdbox-update.path 2>/dev/null || true
    rm -f "$UNIT" "$TIMER" "$PATHU" "$APP_DIR/data/update-status.json" "$APP_DIR/data/update-now"
    systemctl daemon-reload
    echo "BirdBox updater removed."
    exit 0
fi

command -v git >/dev/null || { echo "This needs git." >&2; exit 1; }
[ -d "$APP_DIR/.git" ] || { echo "$APP_DIR isn't a git checkout, so it can't be updated from GitHub." >&2; exit 1; }
mkdir -p "$APP_DIR/data"
chown "$(stat -c %u:%g "$APP_DIR")" "$APP_DIR/data"

cat > "$UNIT" <<EOF2
[Unit]
Description=BirdBox updater: pull main from GitHub and restart the app when it changes
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 $HERE/birdbox_update.py
TimeoutStartSec=20min
EOF2

cat > "$TIMER" <<EOF2
[Unit]
Description=BirdBox updater: hourly check of main on GitHub

[Timer]
OnBootSec=5min
OnUnitActiveSec=1h
RandomizedDelaySec=5min
Persistent=true

[Install]
WantedBy=timers.target
EOF2

cat > "$PATHU" <<EOF2
[Unit]
Description=BirdBox updater: check now when the debug page asks

[Path]
PathExists=$APP_DIR/data/update-now
Unit=birdbox-update.service

[Install]
WantedBy=multi-user.target
EOF2

systemctl daemon-reload
systemctl enable --now birdbox-update.timer birdbox-update.path >/dev/null
# A first check now, report only, so the debug page has something to show. (When
# this script is run by the updater itself, that run is already in progress.)
if [ -z "${INVOCATION_ID:-}" ]; then
    python3 "$HERE/birdbox_update.py" --check || true
fi
echo "BirdBox updater installed: it checks main on GitHub every hour."
echo "Logs: journalctl -u birdbox-update -e"
