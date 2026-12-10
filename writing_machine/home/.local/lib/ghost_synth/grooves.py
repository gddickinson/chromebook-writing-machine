"""Grooves: a drum pattern plus its settings, and the tools that vary it.

A groove is a plain dict (saved as JSON):
  name, tempo, swing, steps, beats, kit, arrangement, grid = {track: [0..3 per step]}
Velocity codes: 0 off, 1 soft, 2 normal, 3 accent (VELOCITY gives the loudness).
  from_preset(name)      - a groove from presets.PATTERNS
  variant(g, level)      - the grid at intensity 0 sparse .. 3 full (any groove, presets or yours)
  with_fill(grid, g, rng)- the last beat (or two) replaced by a fill
  surprise(rng)          - a new groove from Euclidean rhythms
  load_slots()/save_slot(i, g) - "My grooves", 12 slots in ~/.local/share/ghost_synth/grooves.json
"""
import copy, json, os, random

from kits import KITS, TRACKS
from presets import ARRANGEMENTS, PATTERNS

VELOCITY = [0.0, 0.45, 0.8, 1.0]
CODES = {".": 0, "o": 1, "x": 2, "X": 3}
SLOTS = 12
STORE = os.path.expanduser("~/.local/share/ghost_synth/grooves.json")


def blank(steps=16, beats=4):
    return {"name": "Empty", "tempo": 100, "swing": 0.0, "steps": steps, "beats": beats, "kit": "808",
            "arrangement": "Fill every 8", "grid": {t: [0] * steps for t in TRACKS}}


def from_preset(name):
    p = PATTERNS[name]
    steps = p.get("steps", 16)
    g = blank(steps, p.get("beats", 4))
    g.update(name=name, tempo=p["tempo"], swing=p.get("swing", 0.0), kit=p.get("kit", "808"))
    for t, row in p["rows"].items():
        g["grid"][t] = [CODES[c] for c in row.ljust(steps, ".")[:steps]]
    return g


def per_beat(g):
    return max(1, g["steps"] // g["beats"])


def variant(g, level):
    """Grid for intensity level 0..3 (2 = as written)."""
    grid = copy.deepcopy(g["grid"])
    n, spb = g["steps"], per_beat(g)
    on_beat = [i % spb == 0 for i in range(n)]
    half = spb // 2 if spb % 2 == 0 else spb
    on_eighth = [i % half == 0 or (spb == 3 and i % 3 == 2) for i in range(n)]
    if level == 0:
        kick = [v if on_beat[i] else 0 for i, v in enumerate(grid["kick"])]
        if not any(kick) and any(grid["kick"]):
            kick[0] = 2
        grid["kick"] = kick
        for t in ("snare", "clap"):
            grid[t] = [v if on_beat[i] and v >= 2 else 0 for i, v in enumerate(grid[t])]
        grid["hat"] = [1 if on_beat[i] and (grid["hat"][i] or not any(grid["hat"])) else 0 for i in range(n)]
        for t in ("open", "tom_lo", "tom_hi", "perc"):
            grid[t] = [0] * n
    elif level == 1:
        for t in ("open", "tom_lo", "tom_hi", "perc"):
            grid[t] = [0] * n
        grid["snare"] = [v if v >= 2 else 0 for v in grid["snare"]]
        grid["hat"] = [v if on_eighth[i] else 0 for i, v in enumerate(grid["hat"])]
    elif level == 3:
        if any(grid["hat"]):
            grid["hat"] = [v or (1 if (spb % 2 == 0 or not on_beat[i]) else 0) for i, v in enumerate(grid["hat"])]
        last_off = n - max(1, spb // 2)
        grid["open"][last_off] = grid["open"][last_off] or 2
        grid["hat"][last_off] = 0
        grid["kick"][0] = 3
        for i in range(n):
            if on_beat[i] and grid["snare"][i] >= 2:
                grid["snare"][i] = 3
    return grid


def with_fill(grid, g, rng, beats=1):
    """Replace the last `beats` beat(s) with a fill (snare roll, toms down, or a mix)."""
    grid = copy.deepcopy(grid)
    n, spb = g["steps"], per_beat(g)
    start = n - spb * beats
    region = range(start, n)
    for t in ("kick", "snare", "clap", "hat", "open", "tom_lo", "tom_hi"):
        for i in region:
            grid[t][i] = 0
    k = len(region)
    style = rng.choice(["roll", "toms", "mixed", "accents"])
    for j, i in enumerate(region):
        rising = 1 + (2 * j) // max(1, k - 1) if k > 1 else 3
        if style == "roll":
            grid["snare"][i] = min(3, rising)
        elif style == "toms":
            grid["tom_hi" if j < k / 2 else "tom_lo"][i] = 2 if j < k - 1 else 3
        elif style == "mixed":
            grid[["snare", "tom_hi", "tom_lo"][j % 3]][i] = 2 + (j == k - 1)
        else:
            if j % 2 == 0 or j == k - 1:
                grid["snare"][i] = 3 if j == k - 1 else 2
                grid["kick"][i] = 2 if j % 4 == 0 else 0
    return grid


def crash(grid):
    """Mark the downbeat after a fill: accent kick and open hat."""
    grid = copy.deepcopy(grid)
    grid["kick"][0] = 3
    grid["open"][0] = 3
    grid["hat"][0] = 0
    return grid


def euclid(hits, steps, rotate=0):
    pattern = [1 if (i * hits) % steps < hits else 0 for i in range(steps)]
    return pattern[-rotate:] + pattern[:-rotate] if rotate else pattern


def surprise(rng=None, steps=16, beats=4):
    """A fresh groove: Euclidean kick and percussion, a backbeat, hats in eighths or sixteenths."""
    rng = rng or random.Random()
    g = blank(steps, beats)
    spb = steps // beats
    g.update(name="Surprise", tempo=rng.choice([78, 86, 92, 100, 108, 116, 124]),
             swing=rng.choice([0.0, 0.0, 0.08, 0.15]), kit=rng.choice(list(KITS)))
    kick = euclid(rng.choice([3, 4, 5]), steps)
    g["grid"]["kick"] = [3 if i == 0 else 2 * v for i, v in enumerate(kick)]
    back = rng.choice(["snare", "clap"])
    for b in range(1, beats, 2):
        g["grid"][back][b * spb] = 3
    if rng.random() < 0.5:
        g["grid"]["snare"][rng.randrange(steps)] = g["grid"]["snare"][rng.randrange(steps)] or 1
    every = rng.choice([1, 2]) if spb % 2 == 0 else 1
    g["grid"]["hat"] = [(2 if i % spb == 0 else 1) if i % every == 0 else 0 for i in range(steps)]
    g["grid"]["perc"] = [v * 1 for v in euclid(rng.choice([3, 5, 7]), steps, rng.randrange(1, spb + 1))]
    off = rng.randrange(beats) * spb + spb // 2
    g["grid"]["open"][off] = 2
    g["grid"]["hat"][off] = 0
    if rng.random() < 0.4:
        g["grid"]["tom_lo"][steps - spb] = 2
    return g


# --- My grooves -----------------------------------------------------------------------------
def load_slots():
    try:
        slots = json.load(open(STORE)).get("slots", [])
    except (OSError, ValueError):
        slots = []
    return (slots + [None] * SLOTS)[:SLOTS]


def save_slot(i, g):
    slots = load_slots()
    keep = copy.deepcopy(g)
    keep["name"] = f"My {i + 1}: {g['name'].split(': ')[-1]}"
    slots[i] = keep
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    tmp = STORE + ".tmp"
    json.dump({"slots": slots}, open(tmp, "w"), indent=1)
    os.replace(tmp, STORE)
    return keep


def valid_arrangement(name):
    return name if name in ARRANGEMENTS else "Fill every 8"
