"""How OpenStreetMap features look: Protomaps basemap kinds -> styles (colour, fill or line, width by zoom, first
zoom), in the map's dark palette, and `prepare()`, which tags every part of a decoded tile with its style.

Zoom here is the map's view zoom (ui/mapdraw View.zoom; tiles are drawn at 512-1024 px, so tile zoom = view - 1).
"""
import numpy as np

LAYERS = {"earth", "water", "landuse", "roads", "buildings", "places", "boundaries", "pois"}
KEYS = {"kind", "kind_detail", "name", "min_zoom", "population_rank"}

WATER, LAND = (24, 38, 60), (44, 52, 66)
RIVER, RAIL = (40, 70, 110), (92, 90, 116)


def _w(*steps):
    """Width by zoom: _w(1, 12, 2, 15, 3) = 1 below 12, 2 below 15, else 3."""
    def width(z):
        w = steps[0]
        for k in range(1, len(steps), 2):
            if z >= steps[k]:
                w = steps[k + 1]
        return w
    return width


# name: (fill?, colour, width(z), first view zoom). The order is the drawing order.
STYLES = [
    ("earth", True, LAND, None, 0),
    ("farm", True, (47, 56, 66), None, 9),
    ("wet", True, (36, 52, 64), None, 9),
    ("sand", True, (70, 67, 64), None, 9),
    ("wood", True, (40, 58, 58), None, 8),
    ("park", True, (43, 64, 62), None, 8),
    ("urban", True, (54, 60, 76), None, 9),
    ("civic", True, (60, 56, 78), None, 12),
    ("airport", True, (56, 62, 80), None, 10),
    ("paved", True, (58, 64, 80), None, 14),
    ("glacier", True, (72, 84, 104), None, 0),
    ("water", True, WATER, None, 0),
    ("building", True, (68, 76, 94), None, 14),
    ("stream", False, RIVER, _w(1), 13),
    ("river", False, RIVER, _w(1, 12, 2, 15, 3), 0),
    ("path", False, (86, 92, 108), _w(1), 14.5),
    ("minor", False, (100, 106, 124), _w(1, 14, 2, 16, 4), 11),
    ("rail", False, RAIL, _w(1, 14, 2), 9),
    ("runway", False, (88, 96, 116), _w(1, 12, 3, 14, 6), 10),
    ("major", False, (136, 132, 124), _w(1, 11, 2, 14, 3, 16, 5), 0),
    ("highway", False, (170, 140, 96), _w(1, 10, 2, 12, 3, 15, 5, 16, 7), 0),
    ("county", False, (62, 70, 88), _w(1), 9),
    ("region", False, (66, 76, 94), _w(1, 10, 2), 0),
    ("country", False, (92, 104, 124), _w(2), 0),
]
INDEX = {s[0]: i for i, s in enumerate(STYLES)}
LAND_COLOURS = [s[2] for s in STYLES if s[0] in ("earth", "farm", "wood", "park", "urban", "sand", "wet", "civic",
                                                   "airport", "glacier")]

LANDUSE = {}
for style, kinds in {
        "farm": "farmland farmyard orchard vineyard meadow grassland scrub allotments plant_nursery heath",
        "wet": "wetland marsh swamp mud bog reedbed",
        "sand": "beach sand bare_rock scree desert",
        "wood": "wood forest",
        "park": ("park national_park nature_reserve protected_area garden golf_course grass dog_park playground "
                 "pitch recreation_ground cemetery grave_yard village_green zoo theme_park camp_site stadium"),
        "urban": "industrial commercial retail railway brownfield military landfill construction quarry",
        "civic": "hospital school university college kindergarten",
        "airport": "aerodrome runway taxiway apron",
        "paved": "pedestrian platform parking",
        "glacier": "glacier"}.items():
    for k in kinds.split():
        LANDUSE[k] = INDEX[style]
ROADS = {"highway": "highway", "major_road": "major", "minor_road": "minor", "path": "path", "rail": "rail",
         "aeroway": "runway"}
BOUNDS = {"country": "country", "region": "region", "county": "county"}


def style_of(layer, ftype, props):
    """Style index for one feature, or -1 (not drawn as a shape)."""
    kind = props.get("kind")
    if layer == "earth":
        return INDEX["earth"] if ftype == 3 else -1
    if layer == "landuse":
        return LANDUSE.get(kind, -1) if ftype == 3 else -1
    if layer == "water":
        if ftype == 3:
            return INDEX["water"]
        if ftype == 2:
            return INDEX["stream" if kind in ("stream", "ditch", "drain") else "river"]
        return -1
    if layer == "buildings":
        return INDEX["building"] if ftype == 3 else -1
    if layer == "roads" and ftype == 2:
        return INDEX[ROADS[kind]] if kind in ROADS else -1
    if layer == "boundaries" and ftype == 2:
        return INDEX[BOUNDS[kind]] if kind in BOUNDS else -1
    return -1


class Prepared:
    """A decoded layer (mvt.Layer) plus, per part: style index (pstyle), feature (pfeat), bbox (pbox, x0 y0 x1 y1)."""
    __slots__ = ("name", "types", "props", "coords", "pstart", "hole", "pstyle", "pfeat", "pbox", "styles")


def prepare(layers, tile_zoom):
    out = {}
    for name, lay in layers.items():
        p = Prepared()
        p.name, p.types, p.props, p.coords, p.pstart, p.hole = (name, lay.types, lay.props, lay.coords,
                                                               lay.pstart, lay.hole)
        nparts = np.diff(np.asarray(lay.fpart))
        fstyle = np.array([style_of(name, t, pr) for t, pr in zip(lay.types, lay.props)], np.int16)
        p.pstyle = np.repeat(fstyle, nparts) if len(fstyle) else np.zeros(0, np.int16)
        p.pfeat = np.repeat(np.arange(len(lay.types)), nparts)
        starts = lay.pstart[:-1]
        if len(starts):
            c = lay.coords
            p.pbox = np.stack([np.minimum.reduceat(c[:, 0], starts), np.minimum.reduceat(c[:, 1], starts),
                               np.maximum.reduceat(c[:, 0], starts), np.maximum.reduceat(c[:, 1], starts)], 1)
        else:
            p.pbox = np.zeros((0, 4), np.float32)
        p.styles = set(np.unique(p.pstyle).tolist()) - {-1}
        out[name] = p
    return out
