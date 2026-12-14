#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""BirdBox Wi-Fi helper: a hotspot with a captive portal when there's no known Wi-Fi.

Runs on the board itself (not in the app's container), as the service that
tools/wifi/install.sh sets up. It uses NetworkManager (nmcli), which the arduino
user may control.

- Dual mode, when birdbox-ap0.service could add a second Wi-Fi interface (ap0)
  beside wlan0 (tools/wifi/wifi_iface.py, from the INTERCOM project): the hotspot
  stays up all the time on ap0, 2.4 GHz channel 6, so the QR code on the back always
  works, while wlan0 stays on (or joins) any network, 2.4 or 5 GHz. The WCN3990 runs
  the two channels by taking turns. Joining a network keeps the hotspot up; if that
  fails, it tries once more with the hotspot down, so a network on another channel
  can always be joined.
- Single mode (no ap0): when the board has had no network (Wi-Fi or Ethernet) for a
  while, it starts an open hotspot called "BirdBox-Setup" (the same on every box, so one printed QR code
  works for all of them). Phones that join it get a "sign in to
  network" page: every DNS name points at the board, and port 80 redirects to the
  BirdBox debug page, whose Wi-Fi card lists networks to join. If the app isn't
  running, port 80 shows a small Wi-Fi page of its own instead.
- Single mode: while the hotspot is up and nobody has used the portal for a few
  minutes, it drops the hotspot briefly so NetworkManager can retry the known networks (a
  router that was off comes back by itself).
- It serves a small JSON API for the app on a socket file in the app's data/
  folder, which the container can reach: status, scan, saved networks, connect,
  forget, and starting or stopping the hotspot.

Run with --dry-run to serve the API and portal without ever changing the network.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import socket
import socketserver
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
SOCKET_PATH = APP_DIR / "data" / "wifi.sock"
IFACE = "wlan0"
AP_IFACE = "ap0"            # made by birdbox-ap0.service at boot, when the chip allows it
AP_CHANNEL = 6              # dual mode: the hotspot's 2.4 GHz channel (an AP won't start on 5 GHz)
HOTSPOT_CONN = "BirdBox-Hotspot"
HOTSPOT_IP = "10.42.0.1"
APP_PORT = 7000

BOOT_GRACE_S = 90           # after start-up, how long NetworkManager gets to connect
LOST_GRACE_S = 180          # after losing the network (a router restarting takes a while)
IDLE_RETRY_S = 300          # hotspot unused this long: try the known networks again
RETRY_WAIT_S = 40           # how long a retry waits for a known network
CONNECT_TIMEOUT_S = 30


def log(message: str) -> None:
    print(time.strftime("%H:%M:%S"), message, flush=True)


# --- NetworkManager --------------------------------------------------------------

def _split(line: str) -> list[str]:
    """Split nmcli's terse output on unescaped colons."""
    return [part.replace("\\:", ":").replace("\\\\", "\\") for part in re.split(r"(?<!\\):", line)]


def nmcli(*args: str, timeout: float = 20) -> str:
    result = subprocess.run(["nmcli", *args], capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip() or f"nmcli {args[0]} failed")
    return result.stdout


def board_name() -> str:
    return socket.gethostname().split(".")[0] or "birdbox"


# The same on every BirdBox, so one "join Wi-Fi" QR code works for any of them:
#   WIFI:T:nopass;S:BirdBox-Setup;;
# The portal page and debug page say which box you've reached.
HOTSPOT_SSID = "BirdBox-Setup"


def hotspot_ssid() -> str:
    return HOTSPOT_SSID


def dual() -> bool:
    """A second interface for the hotspot exists, so it can run beside the Wi-Fi."""
    return Path(f"/sys/class/net/{AP_IFACE}").exists()


def hotspot_iface() -> str:
    return AP_IFACE if dual() else IFACE


def bind_saved_to_wlan0() -> None:
    """Keep saved networks off ap0: a profile with no interface could start on either."""
    for network in saved():
        try:
            if not nmcli("-g", "connection.interface-name", "connection", "show", network["name"]).strip():
                nmcli("connection", "modify", network["name"], "connection.interface-name", IFACE)
                log(f"Saved network {network['name']!r} now joins on {IFACE} only")
        except RuntimeError as err:
            log(f"Couldn't bind {network['name']!r} to {IFACE}: {err}")


def online_device() -> tuple[str, str] | None:
    """(device type, connection) of a real network that's up: Wi-Fi or Ethernet, not the hotspot."""
    for line in nmcli("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device").splitlines():
        device, kind, state, conn = (_split(line) + ["", "", "", ""])[:4]
        if kind in ("wifi", "ethernet") and state == "connected" and conn != HOTSPOT_CONN:
            return kind, conn
    return None


def hotspot_active() -> bool:
    return any(_split(line)[0] == HOTSPOT_CONN
               for line in nmcli("-t", "-f", "NAME", "connection", "show", "--active").splitlines())


def ip_address() -> str | None:
    for line in nmcli("-t", "-f", "IP4.ADDRESS", "device", "show", IFACE).splitlines():
        value = _split(line)[-1]
        if value:
            return value.split("/")[0]
    return None


def signal_now() -> int | None:
    for line in nmcli("-t", "-f", "IN-USE,SIGNAL", "device", "wifi", "list", "--rescan", "no").splitlines():
        in_use, signal = (_split(line) + ["", ""])[:2]
        if in_use == "*":
            return int(signal or 0)
    return None


def scan(rescan: bool = True) -> list[dict]:
    """Networks in range, strongest first, one entry per name."""
    out = nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                "--rescan", "yes" if rescan else "no", timeout=30)
    best: dict[str, dict] = {}
    for line in out.splitlines():
        in_use, ssid, signal, security = (_split(line) + ["", "", "", ""])[:4]
        if not ssid or ssid == hotspot_ssid():
            continue
        entry = {"ssid": ssid, "signal": int(signal or 0), "secure": bool(security and security != "--"),
                 "in_use": in_use == "*"}
        if ssid not in best or entry["signal"] > best[ssid]["signal"]:
            best[ssid] = entry
    return sorted(best.values(), key=lambda n: (-n["in_use"], -n["signal"]))


def saved() -> list[dict]:
    """Saved Wi-Fi networks (NetworkManager connection profiles), not the hotspot."""
    found = []
    for line in nmcli("-t", "-f", "NAME,TYPE,AUTOCONNECT", "connection", "show").splitlines():
        name, kind, auto = (_split(line) + ["", "", ""])[:3]
        if kind == "802-11-wireless" and name != HOTSPOT_CONN:
            found.append({"name": name, "autoconnect": auto == "yes"})
    return found


def ensure_hotspot_profile() -> None:
    """An open access point on 10.42.0.1, with NetworkManager handing out addresses and DNS.

    Beside the Wi-Fi (dual mode) it's on ap0, channel 6; on its own, on wlan0, any channel.
    """
    band, channel = "bg", (AP_CHANNEL if dual() else 0)
    names = {_split(line)[0] for line in nmcli("-t", "-f", "NAME", "connection", "show").splitlines()}
    settings = ["connection.interface-name", hotspot_iface(),
                "802-11-wireless.ssid", hotspot_ssid(), "802-11-wireless.mode", "ap", "802-11-wireless.band", band,
                "802-11-wireless.channel", str(channel),
                "ipv4.method", "shared", "ipv4.addresses", f"{HOTSPOT_IP}/24", "ipv6.method", "disabled",
                "connection.autoconnect", "no"]
    if HOTSPOT_CONN in names:
        nmcli("connection", "modify", HOTSPOT_CONN, *settings)
    else:
        nmcli("connection", "add", "type", "wifi", "ifname", hotspot_iface(), "con-name", HOTSPOT_CONN, *settings)


# --- The helper ------------------------------------------------------------------

class Helper:
    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run
        self.lock = threading.RLock()
        self.mode = "starting"              # starting, online, offline, hotspot, connecting
        self.offline_since: float | None = time.monotonic()
        self.grace = BOOT_GRACE_S
        self.hotspot_since: float | None = None
        self.last_portal_use = 0.0
        self.last_scan: list[dict] = []
        self.last_error: str | None = None
        self.last_result: str | None = None
        self.manual_hotspot = False
        # Dual mode only:
        self.ap_up = False                  # the hotspot is running beside the Wi-Fi
        self.ap_retry_at = 0.0              # don't (re)start it before this: after a failure, or turned off
        self.ap_note: str | None = None     # why the hotspot isn't up
        if dual() and not dry_run:
            bind_saved_to_wlan0()

    def touch(self) -> None:
        self.last_portal_use = time.monotonic()

    # Network changes. In dry-run mode they're logged, not done.
    def start_hotspot(self, reason: str) -> None:
        where = f" on {AP_IFACE}, 2.4 GHz channel {AP_CHANNEL}" if dual() else ""
        log(f"Starting hotspot {hotspot_ssid()!r}{where}: {reason}")
        try:
            self.last_scan = scan(rescan=True) or self.last_scan   # remember what's around for the portal
            if not dual():
                for network in self.last_scan:
                    network["in_use"] = False                       # the hotspot is about to replace it
        except (RuntimeError, subprocess.TimeoutExpired):
            pass
        if not self.dry_run:
            if dual():
                # NetworkManager may not have taken on ap0 yet (it's made at boot, outside it).
                subprocess.run(["nmcli", "device", "set", AP_IFACE, "managed", "yes"], capture_output=True, timeout=10)
            ensure_hotspot_profile()
            nmcli("connection", "up", HOTSPOT_CONN, timeout=40)
        self.hotspot_since, self.ap_up = time.monotonic(), True
        if not dual() or online_device() is None:
            self.mode = "hotspot"
        self.touch()

    def stop_hotspot(self) -> None:
        if not self.dry_run and hotspot_active():
            nmcli("connection", "down", HOTSPOT_CONN)
        self.hotspot_since, self.ap_up = None, False

    def _join(self, ssid: str, password: str, hidden: bool) -> None:
        try:
            nmcli("device", "wifi", "rescan", "ifname", IFACE, timeout=15)
            time.sleep(3)
        except (RuntimeError, subprocess.TimeoutExpired):
            pass
        args = ["--wait", str(CONNECT_TIMEOUT_S), "device", "wifi", "connect", ssid, "ifname", IFACE]
        if password:
            args += ["password", password]
        if hidden:
            args += ["hidden", "yes"]
        nmcli(*args, timeout=CONNECT_TIMEOUT_S + 10)

    def connect(self, ssid: str, password: str, hidden: bool = False) -> None:
        """Join a network, from the hotspot or not. On failure the hotspot comes back if it was up.

        In dual mode the hotspot stays up while wlan0 joins, so a phone on it keeps the
        page. If that fails for any reason but the password, it tries once more with the
        hotspot down, so any network, on any channel, can be joined.
        """
        with self.lock:
            was_hotspot = self.mode == "hotspot"
            self.mode, self.last_error, self.last_result = "connecting", None, None
            known = {n["name"] for n in saved()}
            log(f"Connecting to {ssid!r}" + (" (hotspot stays up)" if dual() else ""))
            try:
                if self.dry_run:
                    raise RuntimeError("dry run: not connecting")
                if dual():
                    try:
                        self._join(ssid, password, hidden)
                    except (RuntimeError, subprocess.TimeoutExpired) as err:
                        if "Secrets were required" in str(err) or "password" in str(err).lower():
                            raise
                        log(f"Couldn't join {ssid!r} beside the hotspot ({err}): trying without it")
                        self.stop_hotspot()
                        self.ap_retry_at = time.monotonic() + RETRY_WAIT_S   # tick brings it back after
                        self._join(ssid, password, hidden)
                else:
                    self.stop_hotspot()
                    self._join(ssid, password, hidden)
                self.mode, self.offline_since, self.manual_hotspot = "online", None, False
                self.last_result = f"Connected to {ssid}"
                log(self.last_result)
            except (RuntimeError, subprocess.TimeoutExpired) as err:
                message = str(err)
                if "Secrets were required" in message or "802-1X" in message or "password" in message.lower():
                    message = "Wrong password, or the network needs a different kind of login."
                self.last_error = f"Couldn't join {ssid}: {message}"
                log(self.last_error)
                if ssid not in known and not self.dry_run:
                    try:
                        nmcli("connection", "delete", "id", ssid)   # don't keep a profile that never worked
                    except RuntimeError:
                        pass
                if dual():
                    self.mode = "online" if online_device() else ("hotspot" if self.ap_up else "offline")
                elif was_hotspot or online_device() is None:
                    self.start_hotspot("couldn't join the chosen network")
                else:
                    self.mode = "online"

    def save(self, ssid: str, password: str, hidden: bool) -> None:
        """Save a network to join later, without joining now (it can be out of range).

        A password means WPA/WPA2 personal (WPA3 networks usually accept it too);
        no password means an open network. Saving a name that's already saved
        replaces it, e.g. after a password change.
        """
        if not 1 <= len(ssid.encode()) <= 32:
            raise RuntimeError("A network name is 1 to 32 characters")
        if password and not (8 <= len(password) <= 63 or re.fullmatch(r"[0-9a-fA-F]{64}", password)):
            raise RuntimeError("A Wi-Fi password is 8 to 63 characters")
        if ssid == hotspot_ssid():
            raise RuntimeError("That's this box's own hotspot")
        log(f"Saving {ssid!r} to join when it's in range")
        if self.dry_run:
            return
        if ssid in {n["name"] for n in saved()}:
            nmcli("connection", "delete", "id", ssid)
        args = ["connection", "add", "type", "wifi", "ifname", IFACE, "con-name", ssid, "ssid", ssid,
                "connection.autoconnect", "yes", "802-11-wireless.hidden", "yes" if hidden else "no"]
        if password:
            args += ["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password]
        nmcli(*args)

    def forget(self, name: str) -> None:
        if name == HOTSPOT_CONN or name not in {n["name"] for n in saved()}:
            raise RuntimeError(f"No saved network called {name!r}")
        log(f"Forgetting {name!r}")
        if not self.dry_run:
            nmcli("connection", "delete", "id", name)

    def set_hotspot(self, on: bool) -> None:
        with self.lock:
            if dual():
                # The hotspot runs beside the Wi-Fi all the time: "on" brings it back
                # now, "off" takes it down until the portal's idle time has passed.
                self.ap_retry_at = 0.0 if on else time.monotonic() + IDLE_RETRY_S
                if not on:
                    self.stop_hotspot()
                    if online_device() is None:
                        self.mode = "offline"
                return
            if on and self.mode != "hotspot":
                self.manual_hotspot = True
                self.start_hotspot("started from the debug page")
            elif not on and self.mode == "hotspot":
                self.manual_hotspot = False
                self.stop_hotspot()
                self.mode, self.offline_since, self.grace = "offline", time.monotonic(), RETRY_WAIT_S

    # The loop.
    def tick_dual(self) -> None:
        """The hotspot on ap0 all the time, beside whatever wlan0 is doing."""
        with self.lock:
            if self.mode == "connecting":
                return
            now = time.monotonic()
            up = online_device()
            if not self.dry_run:
                self.ap_up = hotspot_active()
            if up:
                if self.mode != "online":
                    log(f"Online via {up[0]} ({up[1]})")
                self.mode, self.offline_since = "online", None
            else:
                if self.mode == "online" or self.offline_since is None:
                    log("Network lost")
                    self.offline_since = now
                self.mode = "hotspot" if self.ap_up else "offline"
            if self.ap_up or now < self.ap_retry_at:
                return
            try:
                self.start_hotspot(f"beside {up[1]}" if up else "no network")
                self.ap_note = None
            except (RuntimeError, subprocess.TimeoutExpired) as err:
                self.ap_retry_at = now + IDLE_RETRY_S
                self.ap_note = f"The hotspot couldn't start: {err}"
                log(self.ap_note)

    def tick(self) -> None:
        if dual():
            return self.tick_dual()
        with self.lock:
            if self.mode == "connecting":
                return
            up = online_device()
            now = time.monotonic()
            if self.mode == "hotspot":
                if not self.dry_run and not hotspot_active():
                    self.mode, self.offline_since, self.grace = "offline", now, RETRY_WAIT_S
                    return
                if now - self.last_portal_use > IDLE_RETRY_S:
                    log("Hotspot unused: trying the known networks")
                    self.stop_hotspot()
                    self.manual_hotspot = False
                    self.mode, self.offline_since, self.grace = "offline", now, RETRY_WAIT_S
                return
            if up:
                if self.mode != "online":
                    log(f"Online via {up[0]} ({up[1]})")
                self.mode, self.offline_since = "online", None
                return
            if self.mode == "online" or self.offline_since is None:
                log("Network lost")
                self.mode, self.offline_since, self.grace = "offline", now, LOST_GRACE_S
            elif now - self.offline_since > self.grace:
                self.start_hotspot("no known network")

    def run(self) -> None:
        while True:
            try:
                self.tick()
            except Exception as err:  # noqa: BLE001 - keep looking after the network whatever happens
                log(f"Check failed: {err}")
            time.sleep(10)

    def status(self) -> dict:
        up = online_device()
        try:
            signal = signal_now() if up and up[0] == "wifi" else None
        except RuntimeError:
            signal = None
        return {
            "installed": True,
            "board": board_name(),                  # find it at <board>.local once it's on Wi-Fi
            "dry_run": self.dry_run,
            "mode": self.mode,
            "connection": up[1] if up else None,
            "via": up[0] if up else None,
            "signal": signal,
            "ip": ip_address(),
            "dual": dual(),
            "hotspot": {"ssid": hotspot_ssid(), "ip": HOTSPOT_IP, "open": True,
                        "manual": self.manual_hotspot,
                        "active": self.ap_up if dual() else self.mode == "hotspot",
                        "channel": AP_CHANNEL if dual() else None,
                        "note": self.ap_note,
                        "retry_in_s": max(0, int(IDLE_RETRY_S - (time.monotonic() - self.last_portal_use)))
                        if self.mode == "hotspot" and not dual() else None},
            "last_error": self.last_error,
            "last_result": self.last_result,
        }


# --- HTTP: the app's API (socket file) and the captive portal (port 80) ------------

def app_running() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{APP_PORT}/", timeout=2):
            return True
    except Exception:  # noqa: BLE001
        return False


PORTAL_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>BirdBox Wi-Fi</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;margin:0;padding:16px;background:#f5f6f4;color:#1d2320}}
main{{max-width:480px;margin:0 auto;background:#fff;border:1px solid #dde2dd;border-radius:12px;padding:16px}}
h1{{font-size:20px;margin:0 0 8px}}label{{display:block;margin:10px 0 4px;color:#6b746f}}
input,select,button{{font:inherit;width:100%;padding:10px;border-radius:8px;border:1px solid #dde2dd;box-sizing:border-box}}
button{{background:#2f7d5b;color:#fff;border:0;margin-top:14px}}button.second{{background:#fff;color:#2f7d5b;border:1px solid #2f7d5b;margin-top:8px}}.err{{color:#c0392b}}.ok{{color:#2f7d5b}}</style></head>
<body><main><h1>🐦 Connect {name} to Wi-Fi</h1>
<p>Choose your network and enter its password. The box leaves this hotspot to join it; if that doesn't work,
the hotspot comes back in about a minute so you can try again.</p>{message}
<form method="post" action="/connect"><label for="ssid">Network</label>
<select id="ssid" name="ssid">{options}</select>
<label for="other">Or type a network name</label><input id="other" name="other" autocomplete="off">
<label for="password">Password</label><input id="password" name="password" type="password" autocomplete="off">
<label><input type="checkbox" name="hidden" value="1" style="width:auto"> It's a hidden network</label>
<button type="submit" name="action" value="connect">Connect</button>
<button type="submit" name="action" value="save" class="second">Save for later (out of range now)</button>
</form></main></body></html>"""


def portal_page(helper: Helper, message: str = "") -> bytes:
    options = "".join(f'<option value="{html.escape(n["ssid"])}">{html.escape(n["ssid"])} '
                      f'({n["signal"]}%{", open" if not n["secure"] else ""})</option>' for n in helper.last_scan)
    if helper.last_error and not message:
        message = f'<p class="err">{html.escape(helper.last_error)}</p>'
    return PORTAL_PAGE.format(name=html.escape(board_name()), options=options or '<option value="">(none found)</option>',
                              message=message).encode()


def make_handler(helper: Helper, portal: bool):
    class Handler(BaseHTTPRequestHandler):
        server_version = "BirdBoxWifi/1"

        def log_message(self, fmt, *args):  # quiet: only errors go to the journal
            pass

        def address_string(self) -> str:
            return "app" if not portal else super().address_string()

        def _send(self, code: int, body: bytes, kind: str = "application/json", headers: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, code: int, data: object):
            self._send(code, json.dumps(data).encode())

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if self.headers.get("Content-Type", "").startswith("application/x-www-form-urlencoded"):
                from urllib.parse import parse_qs
                return {k: v[0] for k, v in parse_qs(raw.decode()).items()}
            return json.loads(raw or b"{}")

        def do_HEAD(self):
            self.do_GET()

        def _on_hotspot(self) -> bool:
            """The request came in over the BirdBox hotspot (in dual mode the home network works too)."""
            try:
                return self.connection.getsockname()[0] == HOTSPOT_IP
            except OSError:
                return helper.mode == "hotspot"

        def do_GET(self):
            if portal:
                helper.touch()
                if not self._on_hotspot():
                    # On the home network, port 80 is just a short way to the debug page.
                    host = (self.headers.get("Host") or "").split(":")[0] or HOTSPOT_IP
                    return self._send(302, b"", "text/plain", {"Location": f"http://{host}:{APP_PORT}/"})
                if app_running():
                    return self._send(302, b"", "text/plain", {"Location": f"http://{HOTSPOT_IP}:{APP_PORT}/#wifi"})
                return self._send(200, portal_page(helper), "text/html; charset=utf-8")
            try:
                if self.path == "/status":
                    return self._json(200, helper.status())
                if self.path.startswith("/scan"):
                    if helper.mode == "hotspot" and not dual():
                        return self._json(200, {"networks": helper.last_scan, "cached": True})
                    try:
                        helper.last_scan = scan(rescan="rescan=0" not in self.path)
                    except (RuntimeError, subprocess.TimeoutExpired):
                        if not dual():
                            raise
                        return self._json(200, {"networks": helper.last_scan, "cached": True})
                    return self._json(200, {"networks": helper.last_scan, "cached": False})
                if self.path == "/saved":
                    return self._json(200, {"networks": saved()})
            except (RuntimeError, subprocess.TimeoutExpired) as err:
                return self._json(502, {"detail": str(err)})
            self._json(404, {"detail": "not found"})

        def do_POST(self):
            try:
                body = self._body()
            except ValueError:
                return self._json(400, {"detail": "bad request"})
            if portal:
                if not self._on_hotspot() or self.path != "/connect":
                    return self._send(403, b"Only on the BirdBox hotspot", "text/plain")
                helper.touch()
                ssid = (body.get("other") or body.get("ssid") or "").strip()
                if not ssid:
                    return self._send(200, portal_page(helper, '<p class="err">Choose a network.</p>'), "text/html; charset=utf-8")
                if body.get("action") == "save":
                    try:
                        helper.save(ssid, body.get("password", ""), bool(body.get("hidden")))
                        msg = (f'<p class="ok">Saved {html.escape(ssid)}. The box joins it by itself when it\'s in '
                               "range. Join a network that's here now to finish setting up.</p>")
                    except (RuntimeError, subprocess.TimeoutExpired) as err:
                        msg = f'<p class="err">{html.escape(str(err))}</p>'
                    return self._send(200, portal_page(helper, msg), "text/html; charset=utf-8")
                threading.Thread(target=helper.connect, args=(ssid, body.get("password", ""), bool(body.get("hidden"))),
                                 daemon=True).start()
                msg = (f'<p class="ok">Joining {html.escape(ssid)}… This hotspot goes away now. If the box '
                       "can't join, the hotspot comes back in about a minute.</p>")
                return self._send(200, portal_page(helper, msg), "text/html; charset=utf-8")
            try:
                if self.path == "/connect":
                    ssid = str(body.get("ssid", "")).strip()
                    if not ssid:
                        return self._json(400, {"detail": "Choose a network"})
                    threading.Thread(target=helper.connect, args=(ssid, str(body.get("password", "")),
                                                                  bool(body.get("hidden"))), daemon=True).start()
                    return self._json(202, {"ok": True, "connecting": ssid})
                if self.path == "/save":
                    helper.save(str(body.get("ssid", "")).strip(), str(body.get("password", "")),
                                bool(body.get("hidden")))
                    return self._json(200, {"ok": True})
                if self.path == "/forget":
                    helper.forget(str(body.get("name", "")))
                    return self._json(200, {"ok": True})
                if self.path == "/hotspot":
                    threading.Thread(target=helper.set_hotspot, args=(bool(body.get("on")),), daemon=True).start()
                    return self._json(202, {"ok": True})
                if self.path == "/touch":
                    helper.touch()          # someone is using the debug page over the hotspot
                    return self._json(200, {"ok": True})
            except (RuntimeError, subprocess.TimeoutExpired) as err:
                return self._json(502, {"detail": str(err)})
            self._json(404, {"detail": "not found"})

    return Handler


class UnixHTTPServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def get_request(self):
        request, _ = super().get_request()
        return request, ("app", 0)


class PortalServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="serve the API and portal, never change the network")
    parser.add_argument("--portal-port", type=int, default=80, help="captive portal port (80 needs the installer)")
    parser.add_argument("--socket", default=str(SOCKET_PATH), help="API socket file, inside the app's data/ folder")
    args = parser.parse_args()

    helper = Helper(dry_run=args.dry_run)
    sock = Path(args.socket)
    sock.parent.mkdir(parents=True, exist_ok=True)
    sock.unlink(missing_ok=True)
    api = UnixHTTPServer(str(sock), make_handler(helper, portal=False))
    os.chmod(sock, 0o660)
    threading.Thread(target=api.serve_forever, name="api", daemon=True).start()
    try:
        portal = PortalServer(("0.0.0.0", args.portal_port), make_handler(helper, portal=True))
        threading.Thread(target=portal.serve_forever, name="portal", daemon=True).start()
        log(f"Captive portal on port {args.portal_port}")
    except OSError as err:
        log(f"No captive portal on port {args.portal_port} ({err}); the debug page still works on :{APP_PORT}")
    log(f"BirdBox Wi-Fi helper{' (dry run)' if args.dry_run else ''}: API at {sock}, hotspot {hotspot_ssid()!r}, "
        + (f"dual mode (hotspot on {AP_IFACE} beside the Wi-Fi)" if dual() else "single mode (hotspot only when offline)"))
    helper.run()


if __name__ == "__main__":
    main()
