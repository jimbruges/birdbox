#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Install the BirdBox Wi-Fi helper: a hotspot with a captive portal whenever the
# board has no known Wi-Fi, and Wi-Fi controls on the debug page.
#
#   sudo sh tools/wifi/install.sh               install (or update) and start it
#   sudo sh tools/wifi/install.sh --uninstall   remove it again
#
# What it changes, all reversible with --uninstall:
# - /etc/NetworkManager/dnsmasq-shared.d/birdbox-portal.conf: while the hotspot is
#   up, every DNS name points at the board, so phones show the sign-in page.
# - /etc/systemd/system/birdbox-wifi.service: runs tools/wifi/birdbox_wifi.py as
#   your user, allowed to listen on port 80 and nothing more.
# - /etc/systemd/system/birdbox-ap0.service: at boot, runs tools/wifi/wifi_iface.py as
#   root to add ap0, a second Wi-Fi interface, so the hotspot stays up beside the
#   Wi-Fi (dual mode). Nothing to install: it talks to the kernel's nl80211.
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "Run it with sudo: sudo sh $0 $*" >&2
    exit 1
fi

HERE=$(cd "$(dirname "$0")" && pwd)
RUN_AS=${SUDO_USER:-arduino}
DNS_CONF=/etc/NetworkManager/dnsmasq-shared.d/birdbox-portal.conf
UNIT=/etc/systemd/system/birdbox-wifi.service
AP_UNIT=/etc/systemd/system/birdbox-ap0.service

if [ "${1:-}" = "--uninstall" ]; then
    systemctl disable --now birdbox-wifi.service 2>/dev/null || true
    systemctl disable birdbox-ap0.service 2>/dev/null || true
    rm -f "$UNIT" "$AP_UNIT" "$DNS_CONF"
    python3 "$HERE/wifi_iface.py" del ap0 >/dev/null 2>&1 || true
    systemctl daemon-reload
    sudo -u "$RUN_AS" nmcli connection delete id BirdBox-Hotspot >/dev/null 2>&1 || true
    echo "BirdBox Wi-Fi helper removed."
    exit 0
fi

command -v nmcli >/dev/null || { echo "This needs NetworkManager (nmcli)." >&2; exit 1; }

mkdir -p "$(dirname "$DNS_CONF")"
cat > "$DNS_CONF" <<'EOF'
# BirdBox captive portal: on the BirdBox hotspot, every name resolves to the board.
address=/#/10.42.0.1
EOF

# Dual mode: a second interface for the hotspot, beside wlan0.
cat > "$AP_UNIT" <<EOF
[Unit]
Description=BirdBox Wi-Fi: second interface (ap0) so the setup hotspot runs beside the Wi-Fi
After=sys-subsystem-net-devices-wlan0.device
Wants=sys-subsystem-net-devices-wlan0.device
Before=NetworkManager.service birdbox-wifi.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/python3 $HERE/wifi_iface.py ensure

[Install]
WantedBy=multi-user.target
EOF

cat > "$UNIT" <<EOF
[Unit]
Description=BirdBox Wi-Fi: hotspot and captive portal when there's no known Wi-Fi
After=NetworkManager.service
Wants=NetworkManager.service

[Service]
User=$RUN_AS
Group=$RUN_AS
ExecStart=/usr/bin/python3 $HERE/birdbox_wifi.py
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=yes
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable birdbox-ap0.service >/dev/null
systemctl restart birdbox-ap0.service || true
journalctl -u birdbox-ap0 -b -n 12 --no-pager -o cat | grep -v "^Started\|^Finished\|^Starting" || true
systemctl enable birdbox-wifi.service >/dev/null
systemctl restart birdbox-wifi.service
sleep 2
if systemctl is-active --quiet birdbox-wifi.service; then
    echo "BirdBox Wi-Fi helper is running."
    if [ -e /sys/class/net/ap0 ]; then
        echo "Dual mode: the open hotspot \"BirdBox-Setup\" (2.4 GHz channel 6) stays up beside the"
        echo "Wi-Fi, 2.4 or 5 GHz, so the QR code on the back always works."
    else
        echo "If this board can't find a known Wi-Fi network for a couple of minutes, it starts"
        echo "the open hotspot \"BirdBox-Setup\" (the same on every box). Join it from a phone to set up Wi-Fi."
    fi
    echo "Logs: journalctl -u birdbox-wifi -f"
else
    echo "The service didn't start. Logs: journalctl -u birdbox-wifi -e" >&2
    exit 1
fi
