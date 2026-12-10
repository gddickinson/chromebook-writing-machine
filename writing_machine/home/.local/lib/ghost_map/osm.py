"""OpenStreetMap detail: Protomaps basemap archives (*.pmtiles) on the memory card, decoded on a thread.

Tiles(dirs).lookup(tz, x, y) -> (tile, z, x, y, exact): the best tile already decoded for view tile (tz, x, y):
the most detailed archive that covers it, or, while that loads, a coarser one (drawn magnified). Missing tiles
are queued for the worker; `changed` is set when new ones are ready, so the screen redraws.
A tile is {layer name: osmstyle.Prepared}. With no archives, `available` is False and the map uses only
Natural Earth.
"""
import glob, os, threading, time
from collections import OrderedDict

import mvt
import osmstyle
from pmtiles import Archive

DIRS = ["/media/library/maps", os.path.expanduser("~/.local/share/ghost_map/osm")]
if os.environ.get("GHOST_MAP_TILES"):                 # tests: other folders (colon-separated)
    DIRS = os.environ["GHOST_MAP_TILES"].split(":")
MISSING = object()


class Tiles:
    def __init__(self, dirs=DIRS, cache_size=40):
        self.sources = []
        for d in dirs:
            for path in sorted(glob.glob(os.path.join(d, "*.pmtiles"))):
                try:
                    self.sources.append(Archive(path))
                except (OSError, ValueError):
                    pass
        # most detailed first; among equals, the smaller area (a region before the world)
        self.sources.sort(key=lambda a: (-a.max_zoom, (a.bounds[2] - a.bounds[0]) * (a.bounds[3] - a.bounds[1])))
        self.cache, self.cache_size = OrderedDict(), cache_size
        self.wanted, self.loading = [], None
        self.cv = threading.Condition()
        self.changed, self.ready_at = False, 0.0
        self.thread = None

    @property
    def available(self):
        return bool(self.sources)

    @property
    def max_zoom(self):
        return max((a.max_zoom for a in self.sources), default=0)

    def _covers(self, a, z, x, y):
        n = 2 ** z
        lon0, lon1 = x / n * 360 - 180, (x + 1) / n * 360 - 180
        b = a.bounds
        lat_top, lat_bottom = _tile_lat(y, n), _tile_lat(y + 1, n)
        return lon1 >= b[0] and lon0 <= b[2] and lat_top >= b[1] and lat_bottom <= b[3]

    def candidates(self, tz, x, y):
        """Keys (source, z, x, y) that could supply view tile (tz, x, y), best first."""
        out = []
        for i, a in enumerate(self.sources):
            z = min(tz, a.max_zoom)
            if z < a.min_zoom:
                continue
            k = (i, z, x >> (tz - z), y >> (tz - z))
            if self._covers(a, *k[1:]) and k not in out:
                out.append(k)
        return out

    def lookup(self, tz, x, y):
        """-> (tile, key, exact) or (None, None, False). Queues the better tiles that are not loaded yet; meanwhile
        the most detailed tile already decoded stands in (a coarser archive, or a lower zoom of the same one)."""
        with self.cv:
            best, exact = None, True
            for k in self.candidates(tz, x, y):
                t = self.cache.get(k)
                if t is MISSING:
                    continue
                if t is None:
                    exact = False
                    if k not in self.wanted:
                        self.wanted.append(k)
                    up = self._coarser(k)
                    if up and (best is None or up[1][1] > best[1][1]):
                        best = up
                    continue
                self.cache.move_to_end(k)
                if best is None or k[1] > best[1][1]:
                    best = (t, k)
                break
            return (best[0], best[1], exact) if best else (None, None, False)

    def _coarser(self, k):
        i, z, x, y = k
        for up in range(1, 6):
            t = self.cache.get((i, z - up, x >> up, y >> up))
            if t is not None and t is not MISSING:
                return t, (i, z - up, x >> up, y >> up)
        return None

    def begin_frame(self):
        """Forget requests from earlier frames (the view moved on)."""
        with self.cv:
            self.wanted = []

    def end_frame(self):
        with self.cv:
            if self.wanted:
                if self.thread is None:
                    self.thread = threading.Thread(target=self._work, daemon=True)
                    self.thread.start()
                self.cv.notify()

    def busy(self):
        with self.cv:
            return bool(self.wanted) or self.loading is not None

    def _work(self):
        while True:
            with self.cv:
                while not self.wanted:
                    self.cv.wait()
                k = self.loading = self.wanted.pop(0)
            try:
                data = self.sources[k[0]].get(*k[1:])
                t = osmstyle.prepare(mvt.decode(data, osmstyle.LAYERS, osmstyle.KEYS), k[1]) if data else MISSING
            except Exception:                         # a damaged tile: show the coarser map instead
                t = MISSING
            with self.cv:
                self.cache[k] = t
                while len(self.cache) > self.cache_size:
                    self.cache.popitem(last=False)
                self.loading = None
                self.changed, self.ready_at = True, time.time()


def _tile_lat(y, n):
    import math
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
