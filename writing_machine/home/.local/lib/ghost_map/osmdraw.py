"""Drawing OpenStreetMap tiles (osm.Tiles) into the map, in osmstyle.STYLES order, each tile clipped to its square.

render(surface, view, tiles, relief) -> (entries, complete). entries: one TileDraw per tile drawn, reused by
osmlabels for names. complete is False while better tiles are still loading (the screen redraws when they arrive).
"""
import math

import numpy as np
import pygame

import osmstyle
from osmstyle import STYLES, WATER

KEY = (255, 0, 255)                  # colour key: holes in polygons (islands in lakes, clearings in woods)
_scratch = {}


class TileDraw:
    """One decoded tile placed on the screen: tile units -> pixels, the clip rectangle, per-layer screen points."""
    def __init__(self, tile, ox, oy, size, clip):
        self.tile, self.ox, self.oy, self.size, self.clip = tile, ox, oy, size, clip
        self._pts, self._vis = {}, {}

    def visible(self, lname):
        """Parts of a layer whose box meets the clip rectangle (and are bigger than a pixel)."""
        v = self._vis.get(lname)
        if v is None:
            p = self.tile[lname]
            b = p.pbox * self.size
            c = self.clip
            v = ((b[:, 2] + self.ox >= c.left) & (b[:, 0] + self.ox <= c.right) & (b[:, 3] + self.oy >= c.top)
                 & (b[:, 1] + self.oy <= c.bottom) & ((b[:, 2] - b[:, 0]) + (b[:, 3] - b[:, 1]) >= 1.0))
            self._vis[lname] = v
        return v

    def points(self, lname, k):
        """Screen points of part k as a list of [x, y]."""
        p = self.tile[lname]
        cache = self._pts.get(lname)
        if cache is None:
            vis = self.visible(lname)
            if vis.sum() > 0.3 * len(vis):           # most of the tile shows: convert it all at once
                xy = np.rint(p.coords * self.size + (self.ox, self.oy)).astype(np.int32).tolist()
                cache = self._pts[lname] = ("all", xy)
            else:
                cache = self._pts[lname] = ("part", {})
        a, b = int(p.pstart[k]), int(p.pstart[k + 1])
        if cache[0] == "all":
            return cache[1][a:b]
        d = cache[1]
        if k not in d:
            d[k] = np.rint(p.coords[a:b] * self.size + (self.ox, self.oy)).astype(np.int32).tolist()
        return d[k]


def place_tiles(view, tiles):
    """Look up every view tile on screen. -> (list of TileDraw, complete, tile zoom)."""
    tz = max(0, min(tiles.max_zoom, int(view.zoom - 1)))
    n = 2 ** tz
    x0, y0, x1, y1 = view.bounds()
    groups, complete = {}, True
    tiles.begin_frame()
    for ty in range(max(0, int(y0 * n)), min(n - 1, int(y1 * n)) + 1):
        for txr in range(math.floor(x0 * n), math.floor(x1 * n) + 1):
            tx, wrap = txr % n, (txr - txr % n) // n
            t, key, exact = tiles.lookup(tz, tx, ty)
            complete &= exact
            sx0, sy0 = view.to_screen(txr / n, ty / n)
            sx1, sy1 = view.to_screen((txr + 1) / n, (ty + 1) / n)
            rect = pygame.Rect(math.floor(sx0), math.floor(sy0), math.ceil(sx1) - math.floor(sx0),
                               math.ceil(sy1) - math.floor(sy0)).clip(0, 0, view.w, view.h)
            if t is None or not rect.w or not rect.h:
                complete &= t is not None or not rect.w or not rect.h
                continue
            groups.setdefault((key, wrap), (t, []))[1].append(rect)
    tiles.end_frame()
    out = []
    for (key, wrap), (t, rects) in groups.items():
        _, z, kx, ky = key
        size = view.scale / 2 ** z
        ox, oy = view.to_screen(kx / 2 ** z + wrap, ky / 2 ** z)
        union = rects[0].unionall(rects[1:])
        if sum(r.w * r.h for r in rects) == union.w * union.h:
            rects = [union]                           # a coarser tile standing in for a whole block: draw once
        out.extend(TileDraw(t, ox, oy, size, r) for r in rects)
    return out, complete, tz


def _fill(surface, td, lname, idx, colour):
    p = td.tile[lname]
    holes = p.hole[idx]
    target = surface
    if holes.any():                                   # draw on a keyed scratch layer so holes stay open
        target = _scratch.get(surface.get_size())
        if target is None:
            target = _scratch[surface.get_size()] = pygame.Surface(surface.get_size())
            target.set_colorkey(KEY)
        target.set_clip(td.clip)
        target.fill(KEY, td.clip)
    for k, h in zip(idx.tolist(), holes.tolist()):
        pts = td.points(lname, k)
        if len(pts) >= 3:
            pygame.draw.polygon(target, KEY if h else colour, pts)
    if target is not surface:
        surface.blit(target, td.clip, td.clip)


def _lines(surface, td, lname, idx, colour, width):
    for k in idx.tolist():
        pts = td.points(lname, k)
        if len(pts) >= 2:
            pygame.draw.lines(surface, colour, False, pts, width)


def draw_style(surface, entries, s, z):
    name, fill, colour, width, first = STYLES[s]
    if z < first:
        return
    for td in entries:
        for lname, p in td.tile.items():
            if s not in p.styles:
                continue
            idx = np.flatnonzero((p.pstyle == s) & td.visible(lname))
            if not len(idx):
                continue
            surface.set_clip(td.clip)
            if fill:
                _fill(surface, td, lname, idx, colour)
            else:
                _lines(surface, td, lname, idx, colour, width(z))
    surface.set_clip(None)


def render(surface, view, tiles, relief, underlay):
    """underlay(surface): draws the coarse Natural Earth land, used where no tile has arrived yet."""
    entries, complete, tz = place_tiles(view, tiles)
    surface.fill(WATER)
    if not complete or not entries:
        underlay(surface)
    z = view.zoom
    last_fill = max(i for i, s in enumerate(STYLES) if s[1] and s[0] != "building")
    for s in range(last_fill + 1):
        draw_style(surface, entries, s, z)
    if z < 11.5:
        relief.apply(surface, view, osmstyle.LAND_COLOURS)
    for s in range(last_fill + 1, len(STYLES)):
        draw_style(surface, entries, s, z)
    return entries, complete
