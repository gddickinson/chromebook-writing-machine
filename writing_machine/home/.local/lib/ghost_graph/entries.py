"""What a typed line means: parse_entry(text) -> Parsed (kind, compiled parts, the parameters it needs).

Kinds (examples):
  function    y = x^2 − 3     x^2 − 3     f(x) = sin x       (y as a function of x)
  xfunction   x = y^2         x = 3                           (x as a function of y: vertical lines too)
  polar       r = 2sin(3θ)                                    (θ from 0 to 2π unless a range is given)
  parametric  (cos 3t, sin 2t)                                (t from 0 to 2π unless a range is given)
  points      (1, 2), (2, 4.1), (3, 5.9)
  region      y < x^2     y ≥ sin x     x > 1                 (shaded)
  slider      a = 2                                           (a number other lines can use)
A range for t or θ goes at the end in braces: (t cos t, t sin t) {0, 6π}. For functions it limits x.
Any other single letter used (a, b, k...) is a parameter: the app gives it a slider.
"""
import re

import numpy as np

from expr import RESERVED, ExprError, compile_expr, split_top

RANGE = re.compile(r"\{([^{}]*)\}\s*$")
DEFAULT_RANGE = (0.0, 2 * np.pi)


class Parsed:
    def __init__(self, kind, parts, names, rng=None, rel=None, slider=None):
        self.kind, self.parts, self.rel, self.slider = kind, parts, rel, slider
        self.params = sorted(n for n in names if n not in RESERVED)
        self.rng = rng                       # (Expr, Expr) or None


def _range(text):
    m = RANGE.search(text)
    if not m:
        return text, None
    ends = [p for p, _ in split_top(m.group(1), ",")]
    if len(ends) != 2:
        raise ExprError("A range is {start, end}")
    return text[:m.start()].rstrip(), tuple(compile_expr(e) for e in ends)


def _tuples(text):
    """'(a, b), (c, d)' -> [(Expr, Expr), ...], or None if the text isn't a list of pairs."""
    pieces = [p.strip() for p, _ in split_top(text, ",")]
    if not pieces or not all(p.startswith("(") and p.endswith(")") for p in pieces):
        return None
    out = []
    for p in pieces:
        inner = [q for q, _ in split_top(p[1:-1], ",")]
        if len(inner) != 2:
            return None
        out.append((compile_expr(inner[0]), compile_expr(inner[1])))
    return out


def parse_entry(text):
    text = text.strip()
    if not text:
        raise ExprError("Empty")
    text, rng = _range(text)
    pairs = _tuples(text)
    if pairs is not None:
        names = set().union(*(a.names | b.names for a, b in pairs))
        if len(pairs) == 1 and "t" in names:
            return Parsed("parametric", pairs[0], names, rng)
        if names & {"x", "y", "θ", "r", "t"}:
            raise ExprError("Points need numbers; for a curve use t: (cos t, sin t)")
        return Parsed("points", pairs, names)
    sides = split_top(text, "=<>≤≥")
    if len(sides) == 1:
        e = compile_expr(text)
        if "y" in e.names:
            raise ExprError("Add “= …” or “< …” to say what y is")
        if "θ" in e.names:
            return Parsed("polar", (e,), e.names, rng)
        return Parsed("function", (e,), e.names, rng)
    if len(sides) != 2:
        raise ExprError("Only one = or < please")
    (left, rel), (right, _) = sides
    rel = {"<=": "≤", ">=": "≥"}.get(rel, rel)
    left, right = left.strip(), right.strip()
    lhs = re.sub(r"\s+", "", left)
    if lhs in ("y", "f(x)", "g(x)", "h(x)") or re.fullmatch(r"[fgh]\d?\(x\)|y\d", lhs):
        target, body = "y", right
    elif lhs in ("x", "r") or (rel == "=" and re.sub(r"\s+", "", right) in ("y", "x", "r")):
        target, body = (lhs, right) if lhs in ("x", "r") else (re.sub(r"\s+", "", right), left)
        if lhs not in ("x", "r") and rel != "=":
            rel = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}[rel]
    elif rel == "=" and re.fullmatch(r"[a-zA-Z]", lhs) and lhs not in RESERVED:
        e = compile_expr(right)
        if e.names:
            raise ExprError(f"{lhs} = … needs a plain number here")
        return Parsed("slider", (e,), set(), slider=lhs)
    else:
        raise ExprError("Start with y =, x =, r =, or a letter for a slider")
    e = compile_expr(body)
    if rel == "=":
        if target == "y":
            if "y" in e.names:
                raise ExprError("y can't be on both sides")
            return Parsed("function", (e,), e.names, rng)
        if target == "x":
            if "x" in e.names:
                raise ExprError("x can't be on both sides")
            return Parsed("xfunction", (e,), e.names, rng)
        return Parsed("polar", (e,), e.names, rng)
    if target == "r":
        raise ExprError("Shading works with y < … or x > …")
    return Parsed("region", (e,), e.names, rel=(target, rel))


def domain(parsed, env):
    """The t or θ range of a curve (or the x range of a function), as numbers, or None for functions."""
    if parsed.rng:
        a, b = (p.value(env) for p in parsed.rng)
        return (a, b) if a != b else None
    return DEFAULT_RANGE if parsed.kind in ("polar", "parametric") else None
