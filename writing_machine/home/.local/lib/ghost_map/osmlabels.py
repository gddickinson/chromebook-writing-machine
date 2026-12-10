"""Names from OpenStreetMap tiles: places (cities to neighbourhoods), road and river names along their lines, and
points of interest when zoomed in. labels(surface, view, entries, fonts) -> taken (list of Rects), for
mapdraw.labels to add mountains, peaks and airports around them.
"""
import math

import numpy as np
import pygame

from mapdraw import put

CITY, VILLAGE, AREA = (200, 206, 218), (170, 178, 192), (138, 146, 164)
STATE, ROAD, WATERNAME, POI = (150, 158, 176), (196, 200, 210), (110, 150, 196), (150, 162, 186)
HALO = (20, 26, 36)
PLACE_ORDER = {"country": 0, "region": 1, "locality": 2, "macrohood": 3, "neighbourhood": 4}
BIG = {"city", "town"}
POI_FIRST = {"park": 15, "national_park": 12, "nature_reserve": 13, "university": 14, "college": 15,
             "hospital": 14, "stadium": 14, "zoo": 14, "museum": 15, "library": 15.5, "school": 15.5,
             "station": 14.5, "aerodrome": 12, "airport": 12, "attraction": 15, "theatre": 15.5, "golf_course": 15,
             "peak": 12, "beach": 14, "lighthouse": 14, "castle": 14, "place_of_worship": 16, "townhall": 15.5,
             "post_office": 16, "fire_station": 16, "police": 16, "marina": 15, "camp_site": 14.5}
POI_ANY = 16.5                                         # from here any named place (shops, cafés...) may show
POI_SKIP = {"bus_stop", "crossing", "traffic_signals", "tree", "bicycle_parking", "parking_entrance",
            "street_lamp", "level_crossing", "parking", "bench", "waste_basket", "toilets"}
_HALOED = {}


def haloed(text, font, colour, angle):
    key = (text, id(font), colour, angle)
    img = _HALOED.get(key)
    if img is None:
        if len(_HALOED) > 1500:
            _HALOED.clear()
        fg, bg = font.render(text, True, colour), font.render(text, True, HALO)
        img = pygame.Surface((fg.get_width() + 2, fg.get_height() + 2), pygame.SRCALPHA)
        for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
            img.blit(bg, (dx, dy))
        img.blit(fg, (1, 1))
        img = pygame.transform.rotate(img, angle) if angle else img
        _HALOED[key] = img
    return img


def _points(entries, lname):
    """Every point feature of a layer on screen: (props, x, y), each name once."""
    seen, out = set(), []
    for td in entries:
        p = td.tile.get(lname)
        if p is None:
            continue
        c = td.clip
        for k in np.flatnonzero(np.asarray(p.types)[p.pfeat] == 1).tolist():
            props = p.props[p.pfeat[k]]
            name = props.get("name")
            if not name or name in seen:
                continue
            x, y = p.coords[p.pstart[k]] * td.size + (td.ox, td.oy)
            if c.collidepoint(x, y):
                seen.add(name)
                out.append((props, float(x), float(y)))
    return out


def places(surface, view, entries, fonts, taken):
    z = view.zoom
    pts = [q for q in _points(entries, "places") if (q[0].get("min_zoom") or 0) <= z - 0.5]
    pts.sort(key=lambda q: (PLACE_ORDER.get(q[0].get("kind"), 5), -(q[0].get("population_rank") or 0)))
    for props, x, y in pts[:160]:
        kind, detail = props.get("kind"), props.get("kind_detail")
        if kind == "locality":
            big = detail in BIG or (props.get("population_rank") or 0) >= 9
            font = fonts["country" if big and (props.get("population_rank") or 0) >= 11 and z < 12 else
                         "city" if big else "peak"]
            colour = CITY if big else VILLAGE
            put(surface, view, taken, props["name"], x, y, font, colour, dot=colour)
        elif kind in ("region", "country"):
            if z < 11:
                put(surface, view, taken, props["name"], x, y, fonts["state" if kind == "region" else "country"],
                    STATE)
        elif z >= 11.5:
            put(surface, view, taken, props["name"], x, y, fonts["region"], AREA)


def line_labels(surface, view, entries, fonts, taken):
    """Road and river names, each once, along the longest straight piece of the line that is on screen."""
    z = view.zoom
    wanted = []
    if z >= 10:
        wanted.append(("water", {"river", "canal"} if z < 13 else {"river", "canal", "stream"}, fonts["region"],
                       WATERNAME))
    if z >= 13.5:
        kinds = {"highway", "major_road"} | ({"minor_road"} if z >= 15 else set()) | ({"path"} if z >= 16 else set())
        wanted.append(("roads", kinds, fonts["peak"], ROAD))
    seen, shown = set(), 0
    for lname, kinds, font, colour in wanted:
        best = {}                                      # name -> (length, x, y, angle)
        for td in entries:
            p = td.tile.get(lname)
            if p is None:
                continue
            vis = td.visible(lname)
            for k in np.flatnonzero(vis & (np.asarray(p.types)[p.pfeat] == 2)).tolist():
                props = p.props[p.pfeat[k]]
                name = props.get("name")
                if not name or name in seen or props.get("kind") not in kinds:
                    continue
                pts = np.asarray(td.points(lname, k), np.float64)
                if len(pts) < 2:
                    continue
                d = np.diff(pts, axis=0)
                seg = np.hypot(d[:, 0], d[:, 1])
                i = int(np.argmax(seg))
                mx, my = (pts[i] + pts[i + 1]) / 2
                if seg[i] > best.get(name, (0,))[0] and td.clip.collidepoint(mx, my):
                    ang = -math.degrees(math.atan2(d[i, 1], d[i, 0]))
                    if ang > 90:
                        ang -= 180
                    elif ang < -90:
                        ang += 180
                    best[name] = (seg[i], mx, my, round(ang / 3) * 3)
        for name, (length, x, y, ang) in sorted(best.items(), key=lambda kv: -kv[1][0]):
            if length < font.size(name)[0] + 12 or shown > 70:
                continue
            img = haloed(name, font, colour, ang)
            r = img.get_rect(center=(int(x), int(y)))
            shrink = r.inflate(-r.w // 4, -r.h // 4) if ang not in (0, 180) else r
            if r.left < 2 or r.right > view.w - 2 or r.top < 2 or r.bottom > view.h - 2:
                continue
            if shrink.collidelist(taken) >= 0:
                continue
            taken.append(shrink)
            surface.blit(img, r)
            seen.add(name)
            shown += 1


def pois(surface, view, entries, fonts, taken):
    z = view.zoom
    if z < 12:
        return
    cand = []
    for props, x, y in _points(entries, "pois"):
        kind = props.get("kind")
        first = POI_FIRST.get(kind, POI_ANY)
        if kind in POI_SKIP or z < first:
            continue
        cand.append((first, props.get("min_zoom") or 20, props["name"], x, y))
    cand.sort()
    for _, _, name, x, y in cand[:90]:
        put(surface, view, taken, name, x, y, fonts["peak"], POI, dot=POI)


def labels(surface, view, entries, fonts):
    taken = []
    places(surface, view, entries, fonts, taken)
    line_labels(surface, view, entries, fonts, taken)
    pois(surface, view, entries, fonts, taken)
    return taken

