# SPDX-License-Identifier: MPL-2.0
"""Where another BirdBox is, in words, for its receipts.

The other unit's latitude and longitude come from its Arduino Cloud Thing. They're
turned into a place name ("near Bedford") with one lookup to OpenStreetMap's
Nominatim service, made in the background and cached in data/places.json, so each
location is looked up once and printing never waits for it. Until a name is known,
or if the lookup fails, receipts show the coordinates instead.

Distance and direction from this box ("206 km S") are worked out here, with no
lookup, whenever both boxes have a location.
"""

from __future__ import annotations

import json
import math
import threading
import urllib.parse
import urllib.request
from pathlib import Path

from arduino.app_utils import Logger

from birdinfo import USER_AGENT

logger = Logger("Places")

CACHE = Path(__file__).resolve().parent.parent / "data" / "places.json"
NOMINATIM = "https://nominatim.openstreetmap.org/reverse"
_lock = threading.Lock()
_pending: set[str] = set()


def _key(lat: float, lon: float) -> str:
    return f"{lat:.3f},{lon:.3f}"      # about 100 m: the same box always gets the same key


def _load() -> dict:
    try:
        return json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}


def coordinates(lat: float, lon: float) -> str:
    return f"{abs(lat):.3f}°{'N' if lat >= 0 else 'S'} {abs(lon):.3f}°{'E' if lon >= 0 else 'W'}"


def distance(here: tuple[float, float] | None, there: tuple[float, float]) -> str | None:
    """'206 km S': great-circle distance and the compass point from here to there."""
    if not here or here == (0.0, 0.0):
        return None
    la1, lo1, la2, lo2 = map(math.radians, (*here, *there))
    km = 2 * 6371 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2
                                        + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    if km < 1:
        return "nearby"
    bearing = math.degrees(math.atan2(math.sin(lo2 - lo1) * math.cos(la2),
                                      math.cos(la1) * math.sin(la2)
                                      - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)))
    point = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][round(((bearing + 360) % 360) / 45) % 8]
    return f"{km:.0f} km {point}" if km >= 10 else f"{km:.1f} km {point}"


def place_name(lat: float, lon: float) -> str | None:
    """The cached place name, or None (and a lookup queued) when it isn't known yet."""
    key = _key(lat, lon)
    with _lock:
        cached = _load().get(key)
        if cached is not None:
            return cached or None          # "" means the lookup found nothing
        if key in _pending:
            return None
        _pending.add(key)
    threading.Thread(target=_look_up, args=(lat, lon, key), name="place-lookup", daemon=True).start()
    return None


def _look_up(lat: float, lon: float, key: str) -> None:
    query = urllib.parse.urlencode({"format": "jsonv2", "lat": f"{lat:.4f}", "lon": f"{lon:.4f}",
                                    "zoom": 14, "accept-language": "en"})
    try:
        request = urllib.request.Request(f"{NOMINATIM}?{query}", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=20) as response:
            address = json.load(response).get("address", {})
        town = next((address[k] for k in ("village", "town", "city", "suburb", "hamlet", "municipality", "county")
                     if address.get(k)), "")
        name = f"near {town}" if town else ""
        logger.info(f"Place for {key}: {name or 'not found'}")
    except Exception as err:  # noqa: BLE001 - offline: coordinates will do, try again next time
        logger.info(f"Couldn't look up the place for {key}: {err}")
        with _lock:
            _pending.discard(key)
        return
    with _lock:
        cache = _load()
        cache[key] = name
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True))
        except OSError as err:
            logger.warning(f"Couldn't save the place name: {err}")
        _pending.discard(key)
