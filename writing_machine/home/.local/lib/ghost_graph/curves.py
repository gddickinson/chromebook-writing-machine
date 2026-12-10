"""Turning lines of the graph into pixels: sample(entry, view, env) -> world-coordinate pieces, and draw_entry().

Functions are sampled about twice per pixel across the window; pieces break where the value is undefined or
jumps across most of the window (asymptotes such as tan x and 1/x), so no false vertical lines are drawn.
Polar and parametric curves use 1500 steps over their range. Regions (y < f(x), x > g(y)) are shaded in strips
3 pixels wide; a strict < or > gets a dashed edge, ≤ and ≥ a solid one. Data sets are dots or a joined line.
"""
import numpy as np
import pygame

from entries import domain
from expr import ExprError

CURVE_STEPS = 1500


def _pieces(xs, ys, view, jump_limit=None):
    """Split sample arrays into finite, connected pieces: [(xs, ys), ...]. With jump_limit, a jump larger than
    that fraction of the window's height that leaves the window starts a new piece (an asymptote)."""
    xs, ys = np.broadcast_arrays(np.asarray(xs, float), np.asarray(ys, float))
    ok = np.isfinite(xs) & np.isfinite(ys)
    brk = np.zeros(len(xs), bool)
    if jump_limit is not None and len(xs) > 1:
        with np.errstate(invalid="ignore"):
            outside = (ys > view.ymax) | (ys < view.ymin)
            brk[1:] = (np.abs(np.diff(ys)) > (view.ymax - view.ymin) * jump_limit) & (outside[1:] | outside[:-1])
    out, start = [], None
    for i in np.flatnonzero(~ok | brk).tolist() + [len(xs)]:
        lo = 0 if start is None else start
        if i > lo:
            out.append((xs[lo:i], ys[lo:i]))
        start = i if i < len(xs) and ok[i] else i + 1
    return [(x, y) for x, y in out if len(x)]


def eval_function(entry, xs, env):
    e = dict(env, x=xs)
    return np.broadcast_to(np.asarray(entry.parsed.parts[0](e), float), np.shape(xs))


def sample(entry, view, env, steps=None):
    """World-coordinate pieces [(xs, ys), ...] for a formula line (not regions or data)."""
    p = entry.parsed
    try:
        rng = domain(p, env)
    except ExprError:
        return []
    if p.kind == "function":
        lo, hi = view.xmin, view.xmax
        if rng:
            lo, hi = max(lo, min(rng)), min(hi, max(rng))
            if lo >= hi:
                return []
        xs = np.linspace(lo, hi, steps or view.rect.w * 2)
        return _pieces(xs, eval_function(entry, xs, env), view, jump_limit=0.8)
    if p.kind == "xfunction":
        ys = np.linspace(view.ymin, view.ymax, steps or view.rect.h * 2)
        xs = np.broadcast_to(np.asarray(p.parts[0](dict(env, y=ys)), float), ys.shape)
        return [(b, a) for a, b in _pieces(ys, xs, _Swap(view), jump_limit=0.8)]
    if p.kind == "polar":
        th = np.linspace(rng[0], rng[1], steps or CURVE_STEPS)
        r = np.broadcast_to(np.asarray(p.parts[0](dict(env, θ=th)), float), th.shape)
        return _pieces(r * np.cos(th), r * np.sin(th), view)
    if p.kind == "parametric":
        t = np.linspace(rng[0], rng[1], steps or CURVE_STEPS)
        e = dict(env, t=t)
        return _pieces(p.parts[0](e), p.parts[1](e), view)
    if p.kind == "points":
        pts = [(a(env), b(env)) for a, b in p.parts]
        return [(np.array([float(x) for x, _ in pts]), np.array([float(y) for _, y in pts]))]
    return []


class _Swap:
    """The view with x and y exchanged (for x = f(y) asymptote checks)."""
    def __init__(self, v):
        self.ymin, self.ymax = v.xmin, v.xmax


def to_screen(view, xs, ys):
    px = np.clip(view.sx(xs), -20000, 20000)
    py = np.clip(view.sy(ys), -20000, 20000)
    return np.column_stack([px, py])


def draw_lines(screen, colour, pts, width=3):
    if len(pts) >= 2:
        pygame.draw.lines(screen, colour, False, pts.tolist(), width)
    elif len(pts) == 1:
        pygame.draw.circle(screen, colour, pts[0].tolist(), width)


def draw_entry(screen, view, entry, env, highlight=False):
    if entry.data is not None:
        return draw_data(screen, view, entry, highlight)
    p = entry.parsed
    colour, width = entry.rgb, 4 if highlight else 3
    if p.kind == "region":
        return draw_region(screen, view, entry, env)
    if p.kind == "slider":
        return
    pieces = sample(entry, view, env)
    if p.kind == "points":
        for x, y in zip(*pieces[0]):
            if np.isfinite(x) and np.isfinite(y):
                pygame.draw.circle(screen, colour, (view.sx(x), view.sy(y)), 7 if highlight else 6)
        return
    for xs, ys in pieces:
        draw_lines(screen, colour, to_screen(view, xs, ys), width)


def draw_region(screen, view, entry, env, strip=3):
    """Shade y < f(x) (or >, ≤, ≥), or x < g(y), with a translucent fill and the edge curve."""
    target, rel = entry.parsed.rel
    r = view.rect
    layer = pygame.Surface(r.size, pygame.SRCALPHA)
    fill = entry.rgb + (60,)
    f = entry.parsed.parts[0]
    if target == "y":
        cols = np.arange(0, r.w, strip)
        xs = view.wx(r.x + cols + strip / 2)
        edge = np.broadcast_to(np.asarray(f(dict(env, x=xs)), float), xs.shape)
        py = np.where(np.isfinite(edge), np.clip(view.sy(edge), r.y - 1, r.bottom + 1) - r.y, np.nan)
        for c, y in zip(cols, py):
            if np.isnan(y):
                continue
            top, bottom = (0, y) if rel in (">", "≥") else (y, r.h)
            if bottom > top:
                layer.fill(fill, (int(c), int(top), strip, int(bottom - top) + 1))
        pieces = _pieces(xs, edge, view, jump_limit=0.8)
    else:
        rows = np.arange(0, r.h, strip)
        ys = view.wy(r.y + rows + strip / 2)
        edge = np.broadcast_to(np.asarray(f(dict(env, y=ys)), float), ys.shape)
        px = np.where(np.isfinite(edge), np.clip(view.sx(edge), r.x - 1, r.right + 1) - r.x, np.nan)
        for row, x in zip(rows, px):
            if np.isnan(x):
                continue
            left, right = (x, r.w) if rel in (">", "≥") else (0, x)
            if right > left:
                layer.fill(fill, (int(left), int(row), int(right - left) + 1, strip))
        pieces = [(b, a) for a, b in _pieces(ys, edge, _Swap(view), jump_limit=0.8)]
    screen.blit(layer, r.topleft)
    dashed = rel in ("<", ">")
    for xs, ys in pieces:
        pts = to_screen(view, xs, ys)
        if not dashed:
            draw_lines(screen, entry.rgb, pts, 2)
            continue
        for i in range(0, len(pts) - 1, 16):            # dashes of about 8 pixels
            draw_lines(screen, entry.rgb, pts[i:i + 9], 2)


def draw_data(screen, view, entry, highlight=False):
    d = entry.data
    xs, ys = np.asarray(d["x"], float), np.asarray(d["y"], float)
    pts = to_screen(view, xs, ys)
    if d.get("style") == "line" and len(pts) > 1:
        order = np.argsort(xs, kind="stable")
        draw_lines(screen, entry.rgb, pts[order], 3)
    radius = 6 if highlight else 5 if len(pts) < 200 else 3
    for x, y in pts:
        if np.isfinite(x) and np.isfinite(y):
            pygame.draw.circle(screen, entry.rgb, (x, y), radius)
