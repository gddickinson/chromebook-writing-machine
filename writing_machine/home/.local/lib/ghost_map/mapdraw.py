"""Drawing the world: layers from ~/.local/share/ghost_map/*.npz (see build_data.py), a viewport in Web Mercator
units (0..1 across the world), and level-of-detail choices by zoom.

View(cx, cy, scale): scale = width of the whole world in pixels. View.zoom = log2(scale / 256).
render(surface, view, layers, fonts) draws sea depths, land, glaciers, built-up areas, lakes, shaded relief (relief.py),
then railways, roads, rivers, state lines, borders and labels (countries, seas, cities, states, mountain ranges and
deserts, peaks, airports).
"""
import math, os

import numpy as np
import pygame

from relief import Relief

DATA = os.path.expanduser("~/.local/share/ghost_map")
OCEAN, LAND, BORDER, COAST = (16, 24, 38), (44, 52, 66), (92, 104, 124), (70, 86, 110)
LAKE, RIVER, STATE = (22, 34, 54), (40, 70, 110), (66, 76, 94)
LABEL, CITY, CAPITAL = (200, 206, 218), (170, 178, 192), (229, 192, 123)
URBAN, RAIL = (55, 62, 78), (92, 90, 116)
ROADS = {2: (156, 132, 98), 1: (124, 110, 92), 0: (90, 94, 104)}          # motorway, main road, other
SEA, STATE_LABEL, REGION, PEAK = (96, 136, 186), (138, 146, 164), (176, 156, 124), (176, 156, 124)
AIRPORT = (150, 162, 186)
SHELF = (27, 40, 60)                                   # sea shallower than 200 m; deeper bands get darker
DEPTHS = [("depth_200", (20, 30, 47)), ("depth_2000", (16, 24, 38)), ("depth_4000", (13, 20, 33)),
          ("depth_6000", (10, 15, 27))]
GLACIER, ICESHELF = (72, 84, 104), (62, 74, 94)


class Layers:
    """Loads each npz once, on first use. .relief = the shaded relief (relief.py)."""
    def __init__(self):
        self.cache = {}
        self.relief = Relief(DATA)

    def __getitem__(self, name):
        if name not in self.cache:
            path = os.path.join(DATA, name + ".npz")
            self.cache[name] = dict(np.load(path)) if os.path.exists(path) else None
        return self.cache[name]


class View:
    def __init__(self, w, h, cx=0.5, cy=0.42, scale=None):
        self.w, self.h = w, h
        self.max_zoom = 14                             # 17 when OpenStreetMap detail is on the card
        self.cx, self.cy = cx, cy
        self.scale = scale or w * 1.0

    @property
    def zoom(self):
        return math.log2(self.scale / 256)

    def clamp(self):
        self.scale = max(self.w * 0.9, min(self.scale, 256 * 2 ** self.max_zoom))
        half_h = self.h / 2 / self.scale
        self.cy = min(max(self.cy, half_h), 1 - half_h) if half_h < 0.5 else 0.5
        self.cx %= 1.0

    def to_screen(self, x, y):
        return (x - self.cx) * self.scale + self.w / 2, (y - self.cy) * self.scale + self.h / 2

    def to_world(self, sx, sy):
        return (sx - self.w / 2) / self.scale + self.cx, (sy - self.h / 2) / self.scale + self.cy

    def zoom_at(self, factor, sx, sy):
        """Zoom by factor, keeping the world point under (sx, sy) still."""
        wx, wy = self.to_world(sx, sy)
        self.scale *= factor
        self.clamp()
        self.cx, self.cy = wx - (sx - self.w / 2) / self.scale, wy - (sy - self.h / 2) / self.scale
        self.clamp()

    def bounds(self):
        x0, y0 = self.to_world(0, 0)
        x1, y1 = self.to_world(self.w, self.h)
        return x0, y0, x1, y1


def lonlat_to_merc(lon, lat):
    lat = max(-85.0, min(85.0, lat))
    return (lon + 180) / 360, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2


def merc_to_lat(y):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))


def detail(zoom):
    """Which layers to draw at this zoom (coarse when far out: the Celeron is slow)."""
    if zoom < 2.6:
        return dict(land="land_110", lakes=None, rivers=None, states=None)
    if zoom < 4.6:
        return dict(land="land_50", lakes="lakes_50", rivers="rivers_50" if zoom > 3.4 else None,
                    states="states_50" if zoom > 3.6 else None)
    return dict(land="land_10", lakes="lakes_10", rivers="rivers_10", states="states_10")


def _clip_edge(p, axis, val, keep_greater):
    """One Sutherland-Hodgman pass, vectorised: keep the part of polygon p on one side of a line."""
    inside = p[:, axis] >= val if keep_greater else p[:, axis] <= val
    if inside.all():
        return p
    if not inside.any():
        return p[:0]
    q = np.roll(p, 1, axis=0)
    was_inside = np.roll(inside, 1)
    denom = p[:, axis] - q[:, axis]
    t = np.divide(val - q[:, axis], denom, out=np.zeros_like(denom), where=denom != 0)
    cross = q + t[:, None] * (p - q)
    pts = np.stack([cross, p], axis=1)                       # for each point: crossing, then the point
    mask = np.stack([inside != was_inside, inside], axis=1)
    return pts[mask]


def clip_polygon(p, w, h, margin=8):
    """Clip a filled polygon to the screen, so huge shapes (a whole continent when zoomed in) stay quick."""
    for axis, val, keep in ((0, -margin, True), (0, w + margin, False), (1, -margin, True), (1, h + margin, False)):
        p = _clip_edge(p, axis, val, keep)
        if len(p) < 3:
            return p[:0]
    return p


def _rings(surface, view, layer, offset, fill=None, line=None, width=1, min_px=1.5):
    """Draw every ring of a layer that is on screen. offset = whole-world shift (-1, 0, 1) for wrapping."""
    if layer is None:
        return
    x0, y0, x1, y1 = view.bounds()
    bb = layer["bbox"]
    vis = np.nonzero((bb[:, 2] + offset >= x0) & (bb[:, 0] + offset <= x1) & (bb[:, 3] >= y0) & (bb[:, 1] <= y1)
                     & (((bb[:, 2] - bb[:, 0]) + (bb[:, 3] - bb[:, 1])) * view.scale >= min_px))[0]
    xy, starts = layer["xy"], layer["starts"]
    ox, oy = view.w / 2 - (view.cx - offset) * view.scale, view.h / 2 - view.cy * view.scale
    for r in vis:
        pts = (xy[starts[r]:starts[r + 1]] * view.scale + (ox, oy)).astype(np.float64)
        if fill:
            pts = clip_polygon(pts, view.w, view.h)
        p = np.round(pts).astype(np.int32)
        keep = np.ones(len(p), bool)
        keep[1:] = np.any(p[1:] != p[:-1], axis=1)                  # drop points in the same pixel
        p = p[keep]
        if len(p) < 2:
            continue
        pl = p.tolist()
        if fill and len(pl) >= 3:
            pygame.draw.polygon(surface, fill, pl)
        if line:
            pygame.draw.lines(surface, line, fill is not None, pl, width)


def _detail_rings(surface, view, layer, offset, colour, fill=False, width=1, cls=None, lead=0.0):
    """A detail layer (roads, rail, urban): only rings whose own zoom threshold (minz) has been reached."""
    if layer is None:
        return
    mask = layer["minz"] <= view.zoom + lead
    if cls is not None:
        mask &= layer["cls"] == cls
    if not mask.any():
        return
    sub = dict(layer, bbox=np.where(mask[:, None], layer["bbox"], np.float32(9)))   # hide the rest off-world
    _rings(surface, view, sub, offset, fill=colour if fill else None, line=None if fill else colour,
           width=width, min_px=2 if fill else 4)


OSM_FROM = 8.0                                         # from this zoom, OpenStreetMap tiles (osm.py) if on the card
ATTRIBUTION = "© OpenStreetMap contributors"


def render(surface, view, layers, fonts, osm=None):
    """Order: sea depths, land and the areas on it, terrain shading, then lines and labels (kept crisp).
    Returns False while OpenStreetMap tiles are still loading (draw again when osm.changed), else True."""
    x0, _, x1, _ = view.bounds()
    offsets = [o for o in (-1, 0, 1) if x1 >= o and x0 <= o + 1]
    if osm is not None and osm.available and view.zoom >= OSM_FROM:
        import osmdraw, osmlabels

        def underlay(s):
            for o in offsets:
                _rings(s, view, layers["land_10"], o, fill=LAND)
        entries, complete = osmdraw.render(surface, view, osm, layers.relief, underlay)
        img = osmlabels.haloed(ATTRIBUTION, fonts["peak"], STATE_LABEL, 0)    # the credit OpenStreetMap asks for
        r = img.get_rect(bottomleft=(6, view.h - 3))
        taken = [r.inflate(8, 4)]
        taken += osmlabels.labels(surface, view, entries, fonts)
        labels(surface, view, layers, fonts, offsets, taken)
        surface.blit(img, r)
        return complete
    surface.fill(SHELF)
    d = detail(view.zoom)
    z = view.zoom
    for o in offsets:
        for name, colour in DEPTHS:
            _rings(surface, view, layers[name], o, fill=colour, min_px=8)
    for o in offsets:
        _rings(surface, view, layers[d["land"]], o, fill=LAND)
    for o in offsets:
        if z >= 2.6:
            _rings(surface, view, layers["glaciers"], o, fill=GLACIER, min_px=3)
        _rings(surface, view, layers["iceshelves"], o, fill=ICESHELF, min_px=3)
        if z >= 3.5:
            _detail_rings(surface, view, layers["urban"], o, URBAN, fill=True, lead=0.6)
        if d["lakes"]:
            _rings(surface, view, layers[d["lakes"]], o, fill=LAKE, min_px=4)
    layers.relief.apply(surface, view, (LAND, URBAN, GLACIER, ICESHELF))
    for o in offsets:
        _rings(surface, view, layers[d["land"]], o, line=COAST)
        if z >= 5:
            _detail_rings(surface, view, layers["rail"], o, RAIL)
        if z >= 3.5:
            for c in (0, 1, 2):
                _detail_rings(surface, view, layers["roads"], o, ROADS[c], cls=c, lead=0.3,
                              width=2 if c == 2 and z >= 6.5 else 1)
    for o in offsets:
        if d["rivers"]:
            _rings(surface, view, layers[d["rivers"]], o, line=RIVER, min_px=6)
        if d["states"]:
            _rings(surface, view, layers[d["states"]], o, line=STATE, min_px=3)
        _rings(surface, view, layers[d["land"]], o, line=BORDER, min_px=3)
    labels(surface, view, layers, fonts, offsets)
    return True


_TEXT = {}                                            # rendered label images, reused between redraws


def text_image(text, font, colour):
    key = (text, id(font), colour)
    img = _TEXT.get(key)
    if img is None:
        if len(_TEXT) > 4000:
            _TEXT.clear()
        img = _TEXT[key] = font.render(text, True, colour)
    return img


def put(surface, view, taken, text, x, y, font, colour, dot=None, icon=None):
    """Draw one label unless it would overlap one already drawn (taken: list of Rects) or leave the screen."""
    img = text_image(text, font, colour)
    r = img.get_rect(midbottom=(x, y - 5)) if dot or icon else img.get_rect(center=(x, y))
    if r.left < 2 or r.right > view.w - 2 or r.top < 2 or r.bottom > view.h - 2:
        return False                                  # only labels that fit entirely on screen
    if r.inflate(8, 4).collidelist(taken) >= 0:          # overlap test in C: much quicker than a Python loop
        return False
    taken.append(r)
    if dot:
        pygame.draw.circle(surface, dot, (int(x), int(y)), 3)
    if icon == "peak":
        pygame.draw.polygon(surface, colour, [(x, y - 4), (x - 4, y + 3), (x + 4, y + 3)])
    elif icon == "plane":                              # a tiny aeroplane: body, wings, tail
        pygame.draw.line(surface, colour, (x, y - 5), (x, y + 5), 2)
        pygame.draw.line(surface, colour, (x - 5, y), (x + 5, y), 2)
        pygame.draw.line(surface, colour, (x - 3, y + 4), (x + 3, y + 4), 1)
    surface.blit(img, r)
    return True


def labels(surface, view, layers, fonts, offsets, taken=None):
    """Country names, then cities by importance, skipping any that would overlap. With `taken` (OpenStreetMap
    labels already drawn), only mountain ranges, deserts, peaks and airports are added."""
    osm = taken is not None
    taken, z = taken if osm else [], view.zoom

    def place(text, x, y, font, colour, dot=None, icon=None):
        put(surface, view, taken, text, x, y, font, colour, dot, icon)

    lb = layers["labels"]

    def extra(kinds):
        """Seas, states, mountain ranges and peaks whose zoom has been reached, on screen, most important first."""
        if lb is None:
            return
        font = {0: "state", 1: "sea", 2: "region", 3: "peak", 4: "peak"}
        colour = {0: STATE_LABEL, 1: SEA, 2: REGION, 3: PEAK, 4: AIRPORT}
        ok = np.isin(lb["kind"], kinds) & (lb["minz"] <= z)
        for o in offsets:
            sx, sy = (lb["x"] + o - view.cx) * view.scale + view.w / 2, (lb["y"] - view.cy) * view.scale + view.h / 2
            for i in np.nonzero(ok & (sx > -60) & (sx < view.w + 60) & (sy > 0) & (sy < view.h))[0][:80]:
                k, name = int(lb["kind"][i]), str(lb["names"][i])
                if k == 3:
                    name = f"{name} {int(lb['elev'][i]):,} m"
                place(name, float(sx[i]), float(sy[i]), fonts.get(font[k], fonts["city"]), colour[k],
                      icon={3: "peak", 4: "plane"}.get(k))

    if osm:
        extra([2, 3, 4])
        return
    land = layers["land_50"]
    if land is not None and z < 6.5:
        for name, lx, ly, rank in zip(land["names"], land["lx"], land["ly"], land["rank"]):
            if rank <= z + 1.6:
                for o in offsets:
                    sx, sy = view.to_screen(lx + o, ly)
                    place(str(name), sx, sy, fonts["country"], LABEL)
    extra([1, 0] if z < 5.5 else [1])                 # oceans and seas; states before towns when zoomed out
    pl = layers["places"]
    if pl is None:
        return
    limit = 6 + 2.2 * max(0, z - 1.5)
    cand = np.nonzero(pl["rank"] <= limit)[0]          # places.npz is sorted by importance
    idx, xs, ys = [], [], []
    for o in offsets:                                  # every copy of the world on screen, then by importance
        sx = (pl["x"][cand] + o - view.cx) * view.scale + view.w / 2
        sy = (pl["y"][cand] - view.cy) * view.scale + view.h / 2
        on = (sx >= 0) & (sx <= view.w) & (sy >= 0) & (sy <= view.h)
        idx.append(cand[on]); xs.append(sx[on]); ys.append(sy[on])
    idx, xs, ys = np.concatenate(idx), np.concatenate(xs), np.concatenate(ys)
    shown = 0
    for j in np.argsort(idx, kind="stable"):
        i = idx[j]
        colour = CAPITAL if pl["capital"][i] else CITY
        before = len(taken)
        place(str(pl["names"][i]), float(xs[j]), float(ys[j]), fonts["city"], colour, dot=colour)
        shown += len(taken) > before
        if shown > 140:
            break
    extra([2, 3, 4] if z < 5.5 else [0, 2, 3, 4])    # mountains and deserts, peaks, airports (states, zoomed in)
