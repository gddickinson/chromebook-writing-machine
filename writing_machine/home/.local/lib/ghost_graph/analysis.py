"""Special points and calculus for y = f(x) lines, worked out numerically for the part of the graph on screen.

special_points(entries, view, env) -> [Point]: roots (crosses y = 0), maxima and minima, crossings between two
lines, and where each line meets the y axis. All brackets are narrowed together with numpy (7 rounds of 16).
slope(entry, x, env), area(entry, a, b, env) (Simpson's rule; NaN where the function isn't defined there).
nearest(entries, view, env, px, py) -> (entry, x, y) on the line closest to a screen point, for tracing.
"""
import math

import numpy as np

from curves import eval_function, sample

MAX_POINTS = 60


class Point:
    def __init__(self, x, y, kind, colour, entries):
        self.x, self.y, self.kind, self.colour, self.entries = x, y, kind, colour, entries

    def describe(self):
        return {"root": "Crosses zero", "max": "Highest nearby", "min": "Lowest nearby", "cross": "Lines cross",
                "yint": "Meets the y axis"}[self.kind]


ROUNDS, GRID = 7, 17          # each round narrows every bracket 16 times: 16^7 ≈ 2.7e8 in all


def _vec(entry, env):
    """f(x) for arrays of any shape."""
    return lambda xs: eval_function(entry, xs, env)


def _refine_roots(f, a, b, scale):
    """All brackets [a, b] with a sign change at once; keep real crossings (not asymptote jumps)."""
    t = np.linspace(0, 1, GRID)
    for _ in range(ROUNDS):
        if not len(a):
            break
        xs = a[:, None] + (b - a)[:, None] * t
        ys = f(xs)
        s = np.sign(ys)
        change = (s[:, :-1] * s[:, 1:] <= 0) & np.isfinite(ys[:, :-1]) & np.isfinite(ys[:, 1:])
        ok = change.any(axis=1)
        j = np.argmax(change, axis=1)
        rows = np.arange(len(a))
        a, b = xs[rows, j][ok], xs[rows, j + 1][ok]
    mid = (a + b) / 2
    with np.errstate(invalid="ignore"):
        good = np.abs(f(mid)) < 1e-6 * max(1.0, scale)
    return mid[good]


def _refine_extrema(f, a, b, sign):
    """Highest (sign 1) or lowest (sign -1) point inside each bracket, all brackets at once."""
    t = np.linspace(0, 1, GRID)
    for _ in range(ROUNDS):
        xs = a[:, None] + (b - a)[:, None] * t
        ys = sign * f(xs)
        j = np.nanargmax(np.where(np.isfinite(ys), ys, -np.inf), axis=1)
        rows = np.arange(len(a))
        a, b = xs[rows, np.maximum(j - 1, 0)], xs[rows, np.minimum(j + 1, GRID - 1)]
    return (a + b) / 2


def _roots(f, xs, ys, scale):
    s = np.sign(ys)
    with np.errstate(invalid="ignore"):
        idx = np.flatnonzero((s[:-1] * s[1:] < 0) & np.isfinite(ys[:-1]) & np.isfinite(ys[1:]))
    exact = list(xs[np.flatnonzero(ys == 0)])
    return exact + list(_refine_roots(f, xs[idx], xs[idx + 1], scale))


def special_points(entries, view, env, steps=1200):
    funcs = [e for e in entries if e.parsed and e.parsed.kind == "function"]
    xs = np.linspace(view.xmin, view.xmax, steps)
    scale = view.ymax - view.ymin
    pts, values = [], {}
    for e in funcs:
        f = _vec(e, env)
        ys = np.asarray(f(xs), float).copy()
        values[id(e)] = ys
        for x in _roots(f, xs, ys, scale):
            pts.append(Point(float(x), 0.0, "root", e.rgb, [e]))
        with np.errstate(invalid="ignore"):
            d = np.diff(ys)
            turn = np.sign(d[:-1]) * np.sign(d[1:]) < 0
        ok = turn & np.isfinite(ys[:-2]) & np.isfinite(ys[1:-1]) & np.isfinite(ys[2:])
        for sign, kind in ((1, "max"), (-1, "min")):
            idx = np.flatnonzero(ok & ((d[:-1] > 0) if sign > 0 else (d[:-1] < 0)))
            if not len(idx):
                continue
            at = _refine_extrema(f, xs[idx], xs[idx + 2], sign)
            vals = f(at)
            with np.errstate(invalid="ignore"):
                near = np.abs(vals - ys[idx + 1]) < 0.05 * scale
            for x, y in zip(at[near], vals[near]):
                pts.append(Point(float(x), float(y), kind, e.rgb, [e]))
        y0 = float(f(np.array([0.0]))[0])
        if view.xmin < 0 < view.xmax and math.isfinite(y0):
            pts.append(Point(0.0, y0, "yint", e.rgb, [e]))
    for i, a in enumerate(funcs):
        for b in funcs[i + 1:]:
            fa, fb = _vec(a, env), _vec(b, env)
            diff = values[id(a)] - values[id(b)]
            for x in _roots(lambda v: fa(v) - fb(v), xs, diff, scale):
                pts.append(Point(float(x), float(fa(np.array([x]))[0]), "cross", a.rgb, [a, b]))
    pts = [p for p in pts if math.isfinite(p.y) and view.ymin <= p.y <= view.ymax]
    return _dedupe(pts, (view.xmax - view.xmin) / view.rect.w * 3)[:MAX_POINTS]


PRIORITY = {"cross": 0, "root": 1, "max": 2, "min": 2, "yint": 3}


def _dedupe(pts, tol):
    """One mark per place: a crossing beats a root, a root beats a turning point, which beats the y axis."""
    out = []
    for p in sorted(pts, key=lambda p: (PRIORITY[p.kind], p.x)):
        if not any(abs(p.x - q.x) < tol and abs(p.y - q.y) < tol * 4 for q in out):
            out.append(p)
    return sorted(out, key=lambda p: p.x)


def slope(entry, x, env):
    h = 1e-5 * max(1.0, abs(x))
    ys = eval_function(entry, np.array([x - h, x + h]), env)
    return float((ys[1] - ys[0]) / (2 * h))


def area(entry, a, b, env, n=4000):
    """∫ f(x) dx from a to b (Simpson's rule). NaN if f isn't defined somewhere in between."""
    if a == b:
        return 0.0
    xs = np.linspace(a, b, n + 1)
    ys = eval_function(entry, xs, env)
    if not np.all(np.isfinite(ys)):
        return math.nan
    h = (b - a) / n
    return float(h / 3 * (ys[0] + ys[-1] + 4 * ys[1:-1:2].sum() + 2 * ys[2:-1:2].sum()))


def nearest(entries, view, env, px, py, reach=40):
    """The line point nearest to (px, py) within `reach` pixels: (entry, x, y) or None."""
    best, best_d = None, reach
    for e in entries:
        if e.data is not None:
            xs, ys = np.asarray(e.data["x"], float), np.asarray(e.data["y"], float)
            pieces = [(xs, ys)]
        elif e.parsed and e.parsed.kind == "function":
            x = view.wx(px)
            y = float(eval_function(e, np.array([x]), env)[0])
            if math.isfinite(y) and abs(view.sy(y) - py) < best_d:
                best, best_d = (e, x, y), abs(view.sy(y) - py)
            pieces = sample(e, view, env, steps=600)
        elif e.parsed and e.parsed.kind in ("xfunction", "polar", "parametric", "points"):
            pieces = sample(e, view, env)
        else:
            continue
        for xs, ys in pieces:
            with np.errstate(invalid="ignore"):
                d = np.hypot(view.sx(xs) - px, view.sy(ys) - py)
            if len(d) and np.nanmin(d) < best_d:
                i = int(np.nanargmin(d))
                best, best_d = (e, float(xs[i]), float(ys[i])), float(d[i])
    return best
