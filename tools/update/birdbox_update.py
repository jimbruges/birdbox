#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""BirdBox updater: keep the app in step with main on GitHub.

Runs on the board itself (not in the app's container), as root, from the
birdbox-update timer (hourly) and path unit (when the debug page creates
data/update-now). tools/update/install.sh sets them up. Each run:

1. Fetches origin/main as the app folder's owner. Nothing more happens if the
   board is already up to date, if auto_update is off in data/settings.json, or if
   the checkout isn't on main.
2. Fast-forwards to origin/main. Local commits, or local edits to files the update
   touches, stop it (git refuses and nothing changes): the status says why.
3. Re-runs the setup scripts whose files changed, if they were installed in the
   first place: tools/wifi/install.sh, and this updater's own install.sh.
4. Restarts the app with arduino-app-cli if it was running, so the new Python and
   sketch are built and started. A changed sketch gets its build cache cleared.

It writes data/update-status.json for the debug page after every check. Only one run
works at a time: an update waits for a check in progress, and a --check leaves it to
the run already going (the installer's first check can meet the timer's).

    birdbox_update.py            check, and update if needed
    birdbox_update.py --check    only fetch and report, never change anything
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import pwd
import subprocess
import time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
DATA = APP_DIR / "data"
STATUS_FILE = DATA / "update-status.json"
REQUEST_FILE = DATA / "update-now"
SETTINGS_FILE = DATA / "settings.json"
BRANCH = "main"
APP_ID = "user:birdbox"

# Setup scripts to run again when their files change: (changed path prefix,
# systemd unit that shows the script was installed, command run as root).
SETUP_SCRIPTS = (
    ("tools/wifi/", "birdbox-wifi.service", ["sh", "tools/wifi/install.sh"]),
    ("tools/update/", "birdbox-update.timer", ["sh", "tools/update/install.sh"]),
)


def log(message: str) -> None:
    print(time.strftime("%H:%M:%S"), message, flush=True)


OWNER = pwd.getpwuid(APP_DIR.stat().st_uid)


def as_owner(*cmd: str, timeout: float = 300) -> str:
    """Run a command as the app folder's owner (git, arduino-app-cli), in the app folder."""
    if os.geteuid() == 0 and OWNER.pw_uid != 0:
        cmd = ("runuser", "-u", OWNER.pw_name, "--", *cmd)
    env = {**os.environ, "HOME": OWNER.pw_dir, "USER": OWNER.pw_name}
    result = subprocess.run(cmd, cwd=APP_DIR, capture_output=True, text=True, timeout=timeout, env=env)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip() or f"{cmd[-1]} failed")
    return result.stdout.strip()


def git(*args: str) -> str:
    return as_owner("git", *args)


def auto_update_on() -> bool:
    try:
        return bool(json.loads(SETTINGS_FILE.read_text()).get("auto_update", True))
    except (OSError, ValueError):
        return True


def unit_exists(unit: str) -> bool:
    return Path("/etc/systemd/system", unit).exists()


def app_running() -> bool:
    try:
        apps = json.loads(as_owner("arduino-app-cli", "app", "ps", "--format", "json")).get("apps", [])
    except (RuntimeError, ValueError) as err:
        log(f"Couldn't ask arduino-app-cli which app is running: {err}")
        return False
    return any(a.get("name") == "BirdBox" and a.get("status") in ("running", "starting") for a in apps)


def write_status(**fields) -> None:
    previous = {}
    try:
        previous = json.loads(STATUS_FILE.read_text())
    except (OSError, ValueError):
        pass
    data = {**previous, **fields, "checked_at": time.time()}
    DATA.mkdir(exist_ok=True)
    tmp = STATUS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    os.chown(tmp, OWNER.pw_uid, OWNER.pw_gid) if os.geteuid() == 0 else None
    tmp.replace(STATUS_FILE)


def take_lock(wait: bool) -> int | None:
    """Lock the data folder for this run (released on exit), or None if another run has it."""
    DATA.mkdir(exist_ok=True)
    lock = os.open(DATA, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock)
        return None
    return lock


def describe(rev: str) -> dict:
    sha, when, subject = git("log", "-1", "--format=%h%x00%ct%x00%s", rev).split("\0")
    return {"sha": sha, "date": int(when), "subject": subject}


def update(check_only: bool) -> None:
    REQUEST_FILE.unlink(missing_ok=True)
    git("fetch", "--quiet", "origin", BRANCH)
    here, there = git("rev-parse", "HEAD"), git("rev-parse", f"origin/{BRANCH}")
    behind = int(git("rev-list", "--count", f"HEAD..origin/{BRANCH}"))
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    common = dict(current=describe("HEAD"), latest=describe(f"origin/{BRANCH}"), behind=behind, branch=branch,
                  enabled=auto_update_on())
    if branch != BRANCH:
        write_status(state="blocked", message=f"Not updating: the board is on branch {branch}, not {BRANCH}"
                     f" (git checkout {BRANCH} to follow it)", **common)
        return
    if here == there or behind == 0:
        write_status(state="up_to_date", message="Up to date", **common)
        return
    if check_only or not common["enabled"]:
        write_status(state="available", message=f"{behind} new commit(s) on {BRANCH}"
                     + ("" if check_only else "; automatic updates are off"), **common)
        return

    changed = git("diff", "--name-only", here, there).splitlines()
    log(f"Updating {here[:7]} -> {there[:7]} ({behind} commits, {len(changed)} files)")
    try:
        git("merge", "--ff-only", "--quiet", f"origin/{BRANCH}")
    except RuntimeError as err:
        write_status(state="blocked", message=f"Not updating: {str(err).splitlines()[-1]}", **common)
        log(f"Fast-forward refused: {err}")
        return

    notes = []
    for prefix, unit, command in SETUP_SCRIPTS:
        if any(path.startswith(prefix) for path in changed) and unit_exists(unit):
            log(f"Running {' '.join(command)}")
            result = subprocess.run(command, cwd=APP_DIR, capture_output=True, text=True, timeout=300,
                                    env={**os.environ, "SUDO_USER": OWNER.pw_name})
            notes.append(f"{command[-1]} {'ran' if result.returncode == 0 else 'failed'}")
            if result.returncode:
                log(result.stderr or result.stdout)

    if app_running():
        if any(path.startswith("sketch/") for path in changed):
            try:
                as_owner("arduino-app-cli", "app", "clean-cache", APP_ID, "--force")
            except RuntimeError as err:
                log(f"Couldn't clear the build cache: {err}")
        log("Restarting the app")
        try:
            as_owner("arduino-app-cli", "app", "restart", str(APP_DIR), timeout=900)
            notes.append("app restarted")
        except RuntimeError as err:
            notes.append(f"app restart failed: {err}")
            log(f"Restart failed: {err}")
    else:
        notes.append("app not running, so not restarted")

    common.update(current=describe("HEAD"), behind=0)
    write_status(state="updated", message="Updated: " + ", ".join(notes), updated_at=time.time(),
                 updated_from=here[:7], **common)
    log("Done: " + ", ".join(notes))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only fetch and report")
    args = parser.parse_args()
    if take_lock(wait=not args.check) is None:
        log("Another update check is already running, leaving it to that one")
        return
    try:
        update(args.check)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as err:
        log(f"Update check failed: {err}")
        write_status(state="error", message=f"Check failed: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
