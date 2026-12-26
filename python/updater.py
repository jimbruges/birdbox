# SPDX-License-Identifier: MPL-2.0
"""Talks to the BirdBox updater (tools/update/birdbox_update.py).

The updater runs on the board itself, from a systemd timer, because the app's
container can't pull from GitHub into the app folder or restart the app. The two
share the app's data/ folder: the updater writes data/update-status.json after
each check, and the app asks for a check now by creating data/update-now (a
systemd path unit is watching for it). Whether it updates at all is the
auto_update setting in data/settings.json, which the updater reads.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
STATUS_FILE = DATA / "update-status.json"
REQUEST_FILE = DATA / "update-now"
INSTALL = "sudo sh tools/update/install.sh"
# The timer checks hourly; a status much older than that means it isn't running.
STALE_S = 3 * 3600


def status() -> dict:
    """The updater's last report, or installed: False with how to install it."""
    try:
        data = json.loads(STATUS_FILE.read_text())
    except (OSError, ValueError):
        return {"installed": False, "install": INSTALL, "requested": REQUEST_FILE.exists()}
    data["installed"] = True
    data["stale"] = time.time() - float(data.get("checked_at", 0)) > STALE_S
    data["requested"] = REQUEST_FILE.exists()
    return data


def request_check() -> None:
    """Ask the updater to check now (and update, if auto_update is on)."""
    if not STATUS_FILE.exists():
        raise ConnectionError(f"The updater isn't installed. On the board, run: {INSTALL}")
    REQUEST_FILE.touch()
