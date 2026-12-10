"""Run on the MacBook: d3-celestial data (github.com/ofrohn/d3-celestial, BSD licence; stars from the HYG
database) -> ~/.local/share/ghost_sky/sky.npz.

    python3 build_data.py SOURCE_DIR OUT.npz
SOURCE_DIR holds stars.6.json, starnames.json, constellations.json, constellations.lines.json, mw.json.
"""
import json
import sys

import numpy as np

# Proper names worth showing (bright or famous); others stay unnamed to keep the chart calm.
FAMOUS = {"Polaris", "Mizar", "Alcor", "Algol", "Mira", "Thuban", "Alcyone", "Albireo", "Castor", "Pollux", "Regulus",
          "Deneb", "Vega", "Altair", "Fomalhaut", "Antares", "Spica", "Arcturus", "Betelgeuse", "Rigel", "Bellatrix",
          "Aldebaran", "Capella", "Procyon", "Sirius", "Canopus", "Achernar", "Hadar", "Acrux", "Mimosa", "Shaula",
          "Alnilam", "Alnitak", "Mintaka", "Saiph", "Dubhe", "Merak", "Alkaid", "Alioth", "Denebola", "Rasalhague",
          "Kochab", "Schedar", "Caph", "Mirach", "Alpheratz", "Hamal", "Markab", "Scheat", "Enif", "Alphard",
          "Alphecca", "Nunki", "Kaus Australis", "Rigil Kentaurus", "Menkar", "Menkalinan", "Elnath", "Adhara"}


def radec(lon, lat):
    return lon % 360, lat


def main(src, out):
    stars = json.load(open(f"{src}/stars.6.json"))["features"]
    names = json.load(open(f"{src}/starnames.json"))
    ra, dec, mag, bv, label, con = [], [], [], [], [], []
    for f in stars:
        r, d = radec(*f["geometry"]["coordinates"])
        m = f["properties"]["mag"]
        try:
            b = float(f["properties"]["bv"])
        except (TypeError, ValueError):
            b = 0.6
        info = names.get(str(f["id"]), {})
        n = info.get("name", "")
        con.append(info.get("c", ""))
        ra.append(r); dec.append(d); mag.append(m); bv.append(b)
        label.append(n if n and (m < 1.6 or n in FAMOUS) else "")

    best = {}                                    # a name used for several stars stays on the brightest only
    for k, n in enumerate(label):
        if n and (n not in best or mag[k] < mag[best[n]]):
            best[n] = k
    label = [n if n and best[n] == k else "" for k, n in enumerate(label)]

    # constellation stick figures: one row per segment (ra1, dec1, ra2, dec2)
    segs = []
    for f in json.load(open(f"{src}/constellations.lines.json"))["features"]:
        for line in f["geometry"]["coordinates"]:
            for (a1, d1), (a2, d2) in zip(line, line[1:]):
                segs.append((a1 % 360, d1, a2 % 360, d2))

    cname, cdesig, cra, cdec, crank = [], [], [], [], []
    for f in json.load(open(f"{src}/constellations.json"))["features"]:
        r, d = radec(*f["geometry"]["coordinates"])
        cname.append(f["properties"]["en"].replace("\u2005", " ")); cdesig.append(f["id"]); cra.append(r); cdec.append(d); crank.append(int(f["properties"]["rank"]))

    # Milky Way: 5 brightness levels of polygons; keep every 2nd point, rings over 6 points
    mw_pts, mw_ring, mw_level = [], [], []
    for f in json.load(open(f"{src}/mw.json"))["features"]:
        level = int(f["id"][2:])
        for poly in f["geometry"]["coordinates"]:
            for ring in poly:
                ring = ring[::2]
                if len(ring) < 6:
                    continue
                mw_ring.append(len(mw_pts)); mw_level.append(level)
                mw_pts.extend((a % 360, d) for a, d in ring)
    np.savez_compressed(
        out, ra=np.float32(ra), dec=np.float32(dec), mag=np.float32(mag), bv=np.float32(bv), label=np.array(label), con=np.array(con),
        segs=np.float32(segs), cname=np.array(cname), cdesig=np.array(cdesig), cra=np.float32(cra), cdec=np.float32(cdec), crank=np.int8(crank),
        mw_pts=np.float32(mw_pts), mw_ring=np.int32(mw_ring + [len(mw_pts)]), mw_level=np.int8(mw_level))
    print(f"{len(ra)} stars ({sum(1 for x in label if x)} named), {len(segs)} line segments, {len(cname)} constellations, "
          f"{len(mw_level)} Milky Way rings ({len(mw_pts)} points)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
