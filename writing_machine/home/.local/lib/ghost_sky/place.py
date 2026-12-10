"""Where the sky is seen from: the last GPS fix or internet estimate the sky app saw, the world map's internet
estimate, or Chicago (this machine's time zone) as a last resort. Used without starting the GPS (daily card)."""
import json
import os
import time

PLACE = os.path.expanduser("~/.cache/ghost_sky/place.json")
IP_CACHE = os.path.expanduser("~/.cache/ghost_map/ip.json")
DEFAULT = {"lat": 41.88, "lon": -87.63, "place": "Chicago (default)", "source": "default"}


def remember(fix):
    """Save a fix from the locator (GPS or internet)."""
    if not fix or fix.get("lat") is None:
        return
    keep = {k: fix.get(k) for k in ("lat", "lon", "place", "source")}
    keep["when"] = time.time()
    os.makedirs(os.path.dirname(PLACE), exist_ok=True)
    tmp = PLACE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(keep, f)
    os.replace(tmp, PLACE)


def last_place():
    for path, key in ((PLACE, None), (IP_CACHE, "fix")):
        try:
            d = json.load(open(path))
            d = d[key] if key else d
            if d.get("lat") is not None:
                return dict(d, source=d.get("source", "ip"))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return dict(DEFAULT)
