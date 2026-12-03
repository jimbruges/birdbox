# SPDX-License-Identifier: MPL-2.0
"""Talks to the BirdBox Wi-Fi helper (tools/wifi/birdbox_wifi.py).

The helper runs on the board itself, because the app's container can't manage
the board's Wi-Fi. It listens on a socket file in the app's data/ folder, which
the container shares. Without the helper installed, status() says so and the
debug page shows how to install it.
"""

from __future__ import annotations

import http.client
import json
import socket
from pathlib import Path

SOCKET = Path(__file__).resolve().parent.parent / "data" / "wifi.sock"
INSTALL = "sudo sh tools/wifi/install.sh"


class _Connection(http.client.HTTPConnection):
    def __init__(self, timeout: float) -> None:
        super().__init__("localhost", timeout=timeout)

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(str(SOCKET))


def _call(method: str, path: str, body: dict | None = None, timeout: float = 10) -> dict:
    if not SOCKET.exists():
        raise ConnectionError(f"The Wi-Fi helper isn't installed. On the board, run: {INSTALL}")
    conn = _Connection(timeout)
    try:
        payload = json.dumps(body).encode() if body is not None else None
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"} if payload else {})
        response = conn.getresponse()
        data = json.loads(response.read() or b"{}")
    except OSError as err:
        raise ConnectionError(f"The Wi-Fi helper isn't answering ({err}). Check: journalctl -u birdbox-wifi") from err
    finally:
        conn.close()
    if response.status >= 400:
        raise RuntimeError(data.get("detail") or f"HTTP {response.status}")
    return data


def status() -> dict:
    try:
        return _call("GET", "/status")
    except ConnectionError as err:
        return {"installed": False, "detail": str(err), "install": INSTALL}


def scan() -> list[dict]:
    return _call("GET", "/scan", timeout=40)["networks"]


def saved() -> list[dict]:
    return _call("GET", "/saved")["networks"]


def connect(ssid: str, password: str, hidden: bool = False) -> None:
    _call("POST", "/connect", {"ssid": ssid, "password": password, "hidden": hidden})


def save(ssid: str, password: str, hidden: bool = False) -> None:
    """Save a network to join by itself later, e.g. one that's out of range now."""
    _call("POST", "/save", {"ssid": ssid, "password": password, "hidden": hidden})


def forget(name: str) -> None:
    _call("POST", "/forget", {"name": name})


def hotspot(on: bool) -> None:
    _call("POST", "/hotspot", {"on": on})


def touch() -> None:
    """Someone is using the debug page: keep the hotspot up while they set up Wi-Fi."""
    try:
        _call("POST", "/touch", {}, timeout=3)
    except (ConnectionError, RuntimeError):
        pass
