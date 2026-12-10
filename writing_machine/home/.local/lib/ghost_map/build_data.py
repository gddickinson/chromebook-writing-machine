"""Build the map's data files from Natural Earth GeoJSON (public domain, naturalearthdata.com).

python3 build_data.py SRC_DIR OUT_DIR
SRC_DIR holds ne_*.geojson from github.com/nvkelso/natural-earth-vector/geojson (names in LAYERS below).
Each layer becomes OUT_DIR/<name>.npz, projected to Web Mercator with x, y in 0..1 (y down):
  xy (N, 2) float32 points; starts (R+1,) int32 ring offsets; bbox (R, 4) float32 per ring (x0, y0, x1, y1)
  plus, for labels: names, lx, ly, rank. Polygons are stored as their outer and inner rings.
  Detail layers (roads, rail, urban) also have minz (R,) float32: the zoom from which a ring is drawn,
  and cls (R,) int8 (roads: 2 motorway, 1 main road, 0 other).
labels.npz: names, x, y, minz, kind (0 state/province, 1 sea, 2 mountains/desert/plain, 3 peak, 4 airport), elev (m).
relief.npz: v0 (4096, 8192) uint8 shaded relief (v1-v3: averaged copies at 1/2, 1/4, 1/8), plate carree (row 0 = 90 N, column 0 = 180 W); 206 = flat.
"""
import json, math, os, sys

import numpy as np

LAYERS = {   # out name: (source file, kind)
    "land_110": ("ne_110m_admin_0_countries", "poly"),
    "land_50": ("ne_50m_admin_0_countries", "poly"),
    "land_10": ("ne_10m_admin_0_countries", "poly"),
    "states_50": ("ne_50m_admin_1_states_provinces_lines", "line"),
    "states_10": ("ne_10m_admin_1_states_provinces_lines", "line"),
    "lakes_50": ("ne_50m_lakes", "poly"),
    "lakes_10": ("ne_10m_lakes", "poly"),
    "rivers_50": ("ne_50m_rivers_lake_centerlines", "line"),
    "rivers_10": ("ne_10m_rivers_lake_centerlines", "line"),
    "roads": ("ne_10m_roads", "line"),
    "rail": ("ne_10m_railroads", "line"),
    "urban": ("ne_10m_urban_areas", "poly"),
    "glaciers": ("ne_10m_glaciated_areas", "poly"),
    "iceshelves": ("ne_10m_antarctic_ice_shelves_polys", "poly"),
    "depth_200": ("ne_10m_bathymetry_K_200", "poly"),         # sea deeper than 200 m, and so on
    "depth_2000": ("ne_10m_bathymetry_I_2000", "poly"),
    "depth_4000": ("ne_10m_bathymetry_G_4000", "poly"),
    "depth_6000": ("ne_10m_bathymetry_E_6000", "poly"),
}
RELIEF_SIZE = (8192, 4096)                                   # shaded relief, from SR_50M (10800 x 5400)
REGION_KINDS = {"Range/mtn", "Desert", "Plateau", "Plain", "Basin", "Delta", "Valley", "Peninsula", "Tundra",
                "Lowland", "Wetlands", "Gorge", "Foothills"}


def ring_minz(name, p):
    """(minz, cls) for one feature of a detail layer, or None to leave it out."""
    if name == "roads":
        if p.get("type") in ("Ferry Route", "Track") or p.get("featurecla") == "Ferry":
            return None
        cls = 2 if p.get("expressway") == 1 else 1 if p.get("type") in ("Major Highway", "Beltway") else 0
        return float(p.get("min_zoom") or 7), cls
    if name == "rail":
        return max(5.0, float(p.get("scalerank", 10)) - 1), 0
    if name == "urban":
        return float(p.get("min_zoom") or 7), 0
    return 0.0, 0
MAX_LAT = 85.0
SIMPLIFY = {"roads": 5e-7, "rail": 5e-7, "urban": 5e-7, "glaciers": 1e-6, "iceshelves": 1e-6,
            "depth_200": 2e-6, "depth_2000": 2e-6, "depth_4000": 2e-6, "depth_6000": 2e-6}    # Douglas-Peucker tolerance (5e-7 of the world = 20 m)


def simplify(a, tol):
    """Douglas-Peucker on an (N, 2) array: drop points closer than tol to the line between kept neighbours."""
    if len(a) < 3:
        return a
    keep = np.zeros(len(a), bool); keep[0] = keep[-1] = True
    stack = [(0, len(a) - 1)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        seg = a[j] - a[i]
        mid = a[i + 1:j] - a[i]
        n = math.hypot(*seg)
        d = np.abs(seg[0] * mid[:, 1] - seg[1] * mid[:, 0]) / n if n else np.hypot(mid[:, 0], mid[:, 1])
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return a[keep]


def merc(lon, lat):
    lat = max(-MAX_LAT, min(MAX_LAT, lat))
    x = (lon + 180.0) / 360.0
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2
    return x, y


def rings_of(geom, kind):
    t, c = geom["type"], geom["coordinates"]
    if kind == "poly":
        polys = [c] if t == "Polygon" else c if t == "MultiPolygon" else []
        return [ring for poly in polys for ring in poly]
    return [c] if t == "LineString" else c if t == "MultiLineString" else []


def build_layer(path, kind, name=""):
    feats = json.load(open(path))["features"]
    pts, starts, boxes, ids, minz, cls = [], [0], [], [], [], []
    names, lx, ly, rank = [], [], [], []
    for i, f in enumerate(feats):
        if not f.get("geometry"):
            continue
        mz = ring_minz(name, f.get("properties", {}))
        if mz is None:
            continue
        for ring in rings_of(f["geometry"], kind):
            xy = [merc(lon, lat) for lon, lat, *_ in ring]
            if len(xy) < 2:
                continue
            a = np.array(xy, dtype=np.float64)
            if name in SIMPLIFY:
                a = simplify(a, SIMPLIFY[name])
            a = a.astype(np.float32)
            pts.append(a); starts.append(starts[-1] + len(a)); ids.append(i); minz.append(mz[0]); cls.append(mz[1])
            boxes.append([a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()])
        p = f.get("properties", {})
        if kind == "poly" and p.get("NAME") and p.get("LABEL_X") is not None:
            x, y = merc(p["LABEL_X"], p["LABEL_Y"])
            names.append(p["NAME"]); lx.append(x); ly.append(y); rank.append(p.get("MIN_LABEL", 5))
    return dict(xy=np.concatenate(pts), starts=np.array(starts, np.int32), bbox=np.array(boxes, np.float32),
                feature=np.array(ids, np.int32), names=np.array(names), lx=np.array(lx, np.float32),
                ly=np.array(ly, np.float32), rank=np.array(rank, np.float32),
                minz=np.array(minz, np.float32), cls=np.array(cls, np.int8))


def centre(geom):
    """A label point for a polygon: the middle of its largest ring's bounding box."""
    rings = rings_of(geom, "poly")
    ring = max(rings, key=lambda r: (max(p[0] for p in r) - min(p[0] for p in r)) * (max(p[1] for p in r) - min(p[1] for p in r)))
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def nice(name):
    return name.title().replace("Mts.", "Mountains") if name.isupper() else name


def build_labels(src):
    rows = []                                     # (name, lon, lat, minz, kind, elev)
    for f in json.load(open(os.path.join(src, "ne_10m_admin_1_states_provinces.geojson")))["features"]:
        p = f["properties"]
        if p.get("name") and p.get("latitude") is not None and p.get("min_label") is not None:
            rows.append((p["name"], p["longitude"], p["latitude"], float(p["min_label"]) - 1, 0, 0))
    for f in json.load(open(os.path.join(src, "ne_10m_geography_marine_polys.geojson")))["features"]:
        p = f["properties"]
        if p.get("name") and f.get("geometry"):
            rows.append((nice(p["name"]), *centre(f["geometry"]), float(p.get("min_label") or 6) - 1, 1, 0))
    for f in json.load(open(os.path.join(src, "ne_10m_geography_regions_polys.geojson")))["features"]:
        p = f["properties"]
        if p.get("NAME") and p.get("FEATURECLA") in REGION_KINDS and f.get("geometry"):
            rows.append((nice(p["NAME"]), *centre(f["geometry"]), float(p.get("MIN_LABEL") or 6) - 0.5, 2, 0))
    for f in json.load(open(os.path.join(src, "ne_10m_geography_regions_elevation_points.geojson")))["features"]:
        p = f["properties"]
        if p.get("name") and p.get("featurecla") == "mountain" and p.get("elevation"):
            lon, lat = f["geometry"]["coordinates"][:2]
            rows.append((p["name"], lon, lat, float(p.get("min_zoom") or 7) - 1, 3, int(p["elevation"])))
    for f in json.load(open(os.path.join(src, "ne_10m_airports.geojson")))["features"]:
        p = f["properties"]
        if p.get("name") and "military" not in p.get("type", "") and p.get("type") != "small":
            lon, lat = f["geometry"]["coordinates"][:2]
            code = p.get("iata_code") or p.get("abbrev") or p["name"]      # "ORD": the city is labelled already
            rows.append((code, lon, lat, max(5.5, float(p.get("scalerank", 9)) + 1), 4, 0))
    rows.sort(key=lambda r: (r[3], r[4]))
    xy = [merc(r[1], r[2]) for r in rows]
    return dict(names=np.array([r[0] for r in rows]), x=np.array([p[0] for p in xy], np.float32),
                y=np.array([p[1] for p in xy], np.float32), minz=np.array([r[3] for r in rows], np.float32),
                kind=np.array([r[4] for r in rows], np.int8), elev=np.array([r[5] for r in rows], np.int16))


def build_places(path):
    feats = json.load(open(path))["features"]
    rows = []
    for f in feats:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"][:2]
        x, y = merc(lon, lat)
        rows.append((p["name"], x, y, p.get("scalerank", 10), p.get("pop_max", 0), 1 if p.get("adm0cap") else 0))
    rows.sort(key=lambda r: (r[3], -r[4]))
    return dict(names=np.array([r[0] for r in rows]), x=np.array([r[1] for r in rows], np.float32),
                y=np.array([r[2] for r in rows], np.float32), rank=np.array([r[3] for r in rows], np.int16),
                pop=np.array([r[4] for r in rows], np.int64), capital=np.array([r[5] for r in rows], np.int8))


def build_relief(src, out):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(os.path.join(src, "sr", "SR_50M.tif")).convert("L").resize(RELIEF_SIZE, Image.LANCZOS)
    levels = [np.array(im, np.uint8)]
    for _ in range(3):                                        # averaged copies at 1/2, 1/4, 1/8 for zoomed-out views
        a = levels[-1].astype(np.float32)
        levels.append(((a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4).round().astype(np.uint8))
    np.savez_compressed(os.path.join(out, "relief.npz"), **{f"v{i}": v for i, v in enumerate(levels)})
    print("relief    ", RELIEF_SIZE)


def main(src, out):
    os.makedirs(out, exist_ok=True)
    for name, (stem, kind) in LAYERS.items():
        data = build_layer(os.path.join(src, stem + ".geojson"), kind, name)
        np.savez_compressed(os.path.join(out, name + ".npz"), **data)
        print(f"{name:10} {len(data['xy']):8d} points {len(data['bbox']):6d} rings")
    data = build_places(os.path.join(src, "ne_10m_populated_places_simple.geojson"))
    np.savez_compressed(os.path.join(out, "places.npz"), **data)
    print(f"places     {len(data['names']):8d}")
    data = build_labels(src)
    np.savez_compressed(os.path.join(out, "labels.npz"), **data)
    print(f"labels     {len(data['names']):8d}", np.bincount(data["kind"]))
    build_relief(src, out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
