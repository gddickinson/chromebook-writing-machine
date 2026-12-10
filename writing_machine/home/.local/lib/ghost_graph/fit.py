"""Fitting a formula to data (like the TI-84's STAT CALC regressions), and simple statistics.

fit(kind, xs, ys) -> Fit with .formula (text the graph understands, e.g. "y = 2.1x + 0.3"),
.r2 (r²; for curves it is worked out on the original y values), .params and .note.
Kinds: linear, quadratic, cubic, exponential (a·e^(bx)), power (a·x^b), log (a + b·ln x), logistic (sigmoid
c / (1 + e^(−k(x − h)))), hill (dose-response: top·x^n / (K^n + x^n)).
summary(values) -> [(label, value)] for one list of numbers.
"""
import math

import numpy as np

KINDS = ["linear", "quadratic", "cubic", "exponential", "power", "log", "logistic", "hill"]
NAMES = {"linear": "Straight line", "quadratic": "Quadratic", "cubic": "Cubic", "exponential": "Exponential",
         "power": "Power", "log": "Logarithmic", "logistic": "Logistic (S-curve)", "hill": "Hill (dose-response)"}


class FitError(Exception):
    pass


class Fit:
    def __init__(self, kind, params, formula, predict, xs, ys, note=""):
        self.kind, self.params, self.formula, self.note = kind, params, formula, note
        pred = predict(xs)
        ss_res = float(np.sum((ys - pred) ** 2))
        ss_tot = float(np.sum((ys - ys.mean()) ** 2))
        self.r2 = 1 - ss_res / ss_tot if ss_tot > 0 else (1.0 if ss_res == 0 else 0.0)
        self.r = (math.copysign(math.sqrt(max(self.r2, 0)), params[0]) if kind == "linear" else None)


def g(v):
    """A coefficient in a formula: 4 significant figures, no exponent clutter for ordinary sizes."""
    if v == 0:
        return "0"
    s = f"{v:.4g}"
    if "e" in s:
        m, e = s.split("e")
        return f"{m}e{int(e)}"
    return s


def _poly_formula(c):
    """[a, b, c] (highest power first) -> 'a x^2 + b x + c' with tidy signs."""
    n = len(c) - 1
    out = ""
    for i, v in enumerate(c):
        p = n - i
        term = g(abs(v)) + ("x" if p == 1 else f"x^{p}" if p > 1 else "")
        out += (("−" if v < 0 else "") + term) if not out else ((" − " if v < 0 else " + ") + term)
    return out


def fit(kind, xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    ok = np.isfinite(xs) & np.isfinite(ys)
    xs, ys = xs[ok], ys[ok]
    need = {"linear": 2, "quadratic": 3, "cubic": 4, "logistic": 4, "hill": 4}.get(kind, 2)
    if len(xs) < need:
        raise FitError(f"Needs at least {need} points")
    if kind in ("linear", "quadratic", "cubic"):
        deg = {"linear": 1, "quadratic": 2, "cubic": 3}[kind]
        c = np.polyfit(xs, ys, deg)
        return Fit(kind, list(c), "y = " + _poly_formula(c), lambda v: np.polyval(c, v), xs, ys)
    if kind == "exponential":
        if np.any(ys <= 0):
            raise FitError("Exponential needs every y above 0")
        b, lna = np.polyfit(xs, np.log(ys), 1)
        a = math.exp(lna)
        return Fit(kind, [a, b], f"y = {g(a)}e^({g(b)}x)", lambda v: a * np.exp(b * v), xs, ys,
                   (f"{'Doubles' if b > 0 else 'Halves'} every {g(abs(math.log(2) / b))}" if b else ""))
    if kind == "power":
        if np.any(xs <= 0) or np.any(ys <= 0):
            raise FitError("Power needs every x and y above 0")
        b, lna = np.polyfit(np.log(xs), np.log(ys), 1)
        a = math.exp(lna)
        return Fit(kind, [a, b], f"y = {g(a)}x^{g(b)}", lambda v: a * np.power(v, b), xs, ys)
    if kind == "log":
        if np.any(xs <= 0):
            raise FitError("Logarithmic needs every x above 0")
        b, a = np.polyfit(np.log(xs), ys, 1)
        return Fit(kind, [a, b], f"y = {g(a)} + {g(b)}ln x".replace("+ -", "− "), lambda v: a + b * np.log(v),
                   xs, ys)
    if kind == "logistic":
        return _logistic(xs, ys)
    if kind == "hill":
        return _hill(xs, ys)
    raise FitError(f"Unknown fit {kind}")


def _search(loss, start, scales, rounds=60):
    """A small derivative-free minimiser (coordinate search with shrinking steps): good enough for 3 numbers."""
    p, best = list(start), loss(start)
    steps = list(scales)
    for _ in range(rounds):
        improved = False
        for i in range(len(p)):
            for d in (steps[i], -steps[i]):
                q = list(p)
                q[i] += d
                v = loss(q)
                if v < best:
                    p, best, improved = q, v, True
        if not improved:
            steps = [s / 2 for s in steps]
    return p


def _logistic(xs, ys):
    c0 = ys.max() * 1.05 if ys.max() > 0 else 1.0
    h0 = xs[np.argmin(np.abs(ys - c0 / 2))]
    span = (xs.max() - xs.min()) or 1.0

    def model(p, v):
        c, k, h = p
        with np.errstate(over="ignore"):
            return c / (1 + np.exp(-k * (v - h)))

    p = _search(lambda q: float(np.sum((ys - model(q, xs)) ** 2)), [c0, 4 / span, h0],
                [c0 / 4, 2 / span, span / 4], rounds=200)
    c, k, h = p
    return Fit("logistic", p, f"y = {g(c)}/(1 + e^(−{g(k)}(x − {g(h)})))".replace("− -", "+ "),
               lambda v: model(p, v), xs, ys, f"Halfway (x = {g(h)}) at y = {g(c / 2)}")


def _hill(xs, ys):
    if np.any(xs < 0):
        raise FitError("Hill needs every x (dose) 0 or above")
    top0 = ys.max() * 1.05 if ys.max() > 0 else 1.0
    pos = xs[xs > 0]
    k0 = float(np.median(pos)) if len(pos) else 1.0

    def model(p, v):
        top, k, n = p
        if k <= 0 or n <= 0:
            return np.full_like(v, np.inf)
        with np.errstate(all="ignore"):
            return top * v ** n / (k ** n + v ** n)

    p = _search(lambda q: float(np.nansum((ys - model(q, xs)) ** 2)), [top0, k0, 1.0], [top0 / 4, k0 / 2, 0.5],
                rounds=200)
    top, k, n = p
    return Fit("hill", p, f"y = {g(top)}x^{g(n)}/({g(k)}^{g(n)} + x^{g(n)})", lambda v: model(p, v), xs, ys,
               f"Half of the top ({g(top / 2)}) at x = {g(k)}  (EC50), Hill number {g(n)}")


def summary(values):
    v = np.asarray([x for x in values if math.isfinite(x)], float)
    if not len(v):
        return [("count", "0")]
    out = [("count", str(len(v))), ("mean", g(v.mean())), ("median", g(float(np.median(v)))),
           ("smallest", g(v.min())), ("largest", g(v.max()))]
    if len(v) > 1:
        out.insert(2, ("std. dev. (sample)", g(float(v.std(ddof=1)))))
    return out
