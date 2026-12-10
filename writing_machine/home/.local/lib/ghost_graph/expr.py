"""Formulas for graphing: a small, safe parser (no eval) that compiles text into a numpy function.

compile_expr(text) -> Expr. Expr(env) evaluates with numpy arrays or numbers in env (for example {"x": xs,
"a": 2.0}); undefined places (sqrt of a negative, 1/0) come out as NaN, never as an error.
Expr.names: the variable names it uses (x, y, t, θ and parameters such as a, b, k).

Understands: + − × ÷ (also + - * /), ^ (right to left), unary minus (-x^2 = -(x^2)), implicit multiplication
(2x, 3(x+1), ax, x sin x, (x+1)(x-1)), postfix ! (factorial), numbers like 1.5e-3, constants π pi e, θ or theta,
the functions sin cos tan sec csc cot asin acos atan sinh cosh tanh ln log log2 sqrt √ cbrt exp abs floor ceil
round sign, and with brackets: min(a, b), max(a, b), mod(a, b), log(x, base), root(x, n).
Angles are in radians, as on a graphing calculator's graph screen.
split_top(text, chars) helps the entry parser find = < > and commas outside brackets.
"""
import math
import re

import numpy as np

CONSTS = {"π": math.pi, "pi": math.pi, "e": math.e}
ALIASES = {"theta": "θ", "√": "sqrt", "arcsin": "asin", "arccos": "acos", "arctan": "atan"}
_gamma = np.frompyfunc(lambda v: math.gamma(v + 1) if v > -1 or v != int(v) else math.nan, 1, 1)


def _fact(v):
    with np.errstate(all="ignore"):
        try:
            return np.asarray(_gamma(np.asarray(v, float)), float)
        except (OverflowError, ValueError):
            return np.full(np.shape(v), np.nan)


ONE = {
    "sin": np.sin, "cos": np.cos, "tan": np.tan, "sec": lambda v: 1 / np.cos(v), "csc": lambda v: 1 / np.sin(v),
    "cot": lambda v: 1 / np.tan(v), "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan, "sinh": np.sinh,
    "cosh": np.cosh, "tanh": np.tanh, "ln": np.log, "log": np.log10, "log2": np.log2, "sqrt": np.sqrt,
    "cbrt": np.cbrt, "exp": np.exp, "abs": np.abs, "floor": np.floor, "ceil": np.ceil, "round": np.round,
    "sign": np.sign,
}
MANY = {"min": (2, np.minimum), "max": (2, np.maximum), "mod": (2, np.mod),
        "root": (2, lambda v, n: np.sign(v) * np.abs(v) ** (1 / n)),
        "log": (2, lambda v, b: np.log(v) / np.log(b))}
KNOWN = sorted(set(ONE) | set(MANY) | set(CONSTS) | set(ALIASES), key=len, reverse=True)
TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|([A-Za-zπθ√]+)|"
                   r"(\*\*|<=|>=|[-+*/^()!,=<>≤≥×÷−·]))")
RESERVED = {"x", "y", "t", "θ", "r"}


class ExprError(Exception):
    pass


def tokenize(text):
    text = text.replace("×", "*").replace("·", "*").replace("÷", "/").replace("−", "-")
    pos, out = 0, []
    while pos < len(text):
        if not text[pos:].strip():
            break
        m = TOKEN.match(text, pos)
        if not m:
            raise ExprError(f"I don't understand “{text[pos:].strip()[:6]}”")
        num, name, op = m.groups()
        if num is not None:
            out.append(("num", float(num)))
        elif name is not None:
            out.extend(split_name(name))
        else:
            out.append(("op", {"**": "^", "<=": "≤", ">=": "≥"}.get(op, op)))
        pos = m.end()
    return out


def split_name(name):
    """'asinx' -> asin, x; 'ax' -> a, x; 'theta' -> θ. Unknown letters are single-letter variables."""
    out, rest = [], name
    while rest:
        raw = next((n for n in KNOWN if rest.startswith(n)), None)
        if raw:
            hit = ALIASES.get(raw, raw)
            out.append(("const", hit) if hit in CONSTS else ("func", hit) if hit in ONE or hit in MANY
                       else ("var", hit))
            rest = rest[len(raw):]
        else:
            out.append(("var", rest[0]))
            rest = rest[1:]
    return out


class Expr:
    """ti: the formula as TI-BASIC text (X, T, theta, letters for parameters), or None if the TI-84 can't do it."""

    def __init__(self, fn, names, text, ti=None):
        self.fn, self.names, self.text, self.ti = fn, frozenset(names), text, ti

    def __call__(self, env):
        with np.errstate(all="ignore"):
            v = self.fn(env)
        return v

    def value(self, env=None):
        """A single number (for constants such as a slider's value or a domain end)."""
        v = np.asarray(self(env or {}), float)
        if v.size != 1 or not np.isfinite(v):
            raise ExprError("That isn't a number")
        return float(v)


TI_ONE = {"sin": "sin(", "cos": "cos(", "tan": "tan(", "asin": "sin^-1(", "acos": "cos^-1(", "atan": "tan^-1(",
          "sinh": "sinh(", "cosh": "cosh(", "tanh": "tanh(", "ln": "ln(", "log": "log(", "sqrt": "sqrt(",
          "cbrt": "cuberoot(", "exp": "e^(", "abs": "abs(", "floor": "int(", "round": "round("}
TI_CONST = {"π": "pi", "pi": "pi", "e": "[e]"}


def _ti_call(name, args):
    """TI-BASIC text for a function call, or None if the TI-84 has no such function."""
    a = args[0]
    if name in TI_ONE and len(args) == 1:
        return TI_ONE[name] + a + ")"
    if name in ("sec", "csc", "cot"):
        return "(1/" + {"sec": "cos(", "csc": "sin(", "cot": "tan("}[name] + a + "))"
    if name == "ceil":
        return "(-int(-" + a + "))"
    if name == "log2":
        return "(ln(" + a + ")/ln(2))"
    if len(args) == 2:
        b = args[1]
        return {"min": "min(" + a + "," + b + ")", "max": "max(" + a + "," + b + ")",
                "mod": "(" + a + "-" + b + "*int(" + a + "/" + b + "))",
                "root": "(" + b + "xroot" + a + ")", "log": "(ln(" + a + ")/ln(" + b + "))"}.get(name)
    return None


class Parser:
    """Each rule returns (fn, ti): a numpy function of env, and the same formula as TI-BASIC text (or None)."""

    def __init__(self, tokens):
        self.t, self.i, self.names = tokens, 0, set()

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, op):
        if self.peek() == ("op", op):
            self.take()
            return True
        return False

    @staticmethod
    def join(a, op, b):
        return None if a is None or b is None else "(" + a + op + b + ")"

    def sum(self):
        f, ft = self.product()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            g, gt = self.product()
            f = (lambda a, b: lambda e: a(e) + b(e))(f, g) if op == "+" else (lambda a, b: lambda e: a(e) - b(e))(f, g)
            ft = self.join(ft, op, gt)
        return f, ft

    def starts_value(self):
        kind, val = self.peek()
        return kind in ("num", "var", "const", "func") or (kind, val) == ("op", "(")

    def product(self):
        f, ft = self.unary()
        while True:
            kind, val = self.peek()
            if kind == "op" and val in "*/":
                self.take()
                g, gt = self.unary()
            elif self.starts_value():
                val = "*"
                g, gt = self.power()
            else:
                return f, ft
            f = (lambda a, b: lambda e: a(e) * b(e))(f, g) if val == "*" else (lambda a, b: lambda e: a(e) / b(e))(f, g)
            ft = self.join(ft, val, gt)

    def unary(self):
        if self.expect("-"):
            g, gt = self.unary()
            return (lambda e: -g(e)), (None if gt is None else "(~" + gt + ")")
        if self.expect("+"):
            return self.unary()
        return self.power()

    def power(self):
        base, bt = self.postfix()
        if self.expect("^"):
            exp, et = self.unary()
            return (lambda e: _pow(base(e), exp(e))), self.join(bt, "^", et)
        return base, bt

    def postfix(self):
        f, ft = self.atom()
        while self.expect("!"):
            f = (lambda a: lambda e: _fact(a(e)))(f)
            ft = None if ft is None else "(" + ft + "!)"
        return f, ft

    def atom(self):
        kind, val = self.take()
        if kind == "num":
            return (lambda e: val), repr(val).removesuffix(".0").replace("e-", "|E~").replace("e+", "|E")
        if kind == "const":
            c = CONSTS[val]
            return (lambda e: c), TI_CONST[val]
        if kind == "var":
            self.names.add(val)
            ti = {"θ": "theta", "r": None}.get(val, val.upper()) if len(val) == 1 or val == "θ" else None
            return (lambda e: e[val]), ti
        if (kind, val) == ("op", "("):
            f = self.sum()
            self.expect(")")                      # a missing ")" at the end is forgiven
            return f
        if kind == "func":
            return self.call(val)
        raise ExprError("Something is missing" if kind is None else f"“{val}” is out of place")

    def call(self, name):
        if self.peek() == ("op", "("):
            self.take()
            args = [self.sum()]
            while self.expect(","):
                args.append(self.sum())
            self.expect(")")
        else:
            args = [self.power()]                 # sin x, sin 2x = sin(2)·x as on a calculator
        tis = [a[1] for a in args]
        ti = None if None in tis else _ti_call(name, tis)
        if len(args) == 1 and name in ONE:
            fn, a = ONE[name], args[0][0]
            return (lambda e: fn(a(e))), ti
        if name in MANY and len(args) == MANY[name][0]:
            fn, a, b = MANY[name][1], args[0][0], args[1][0]
            return (lambda e: fn(a(e), b(e))), ti
        raise ExprError(f"{name} needs {MANY[name][0] if name in MANY else 1} number(s) in brackets")


def _pow(a, b):
    """Real powers: odd roots of negatives work (x^(1/3)); anything complex is NaN."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    r = np.power(a, b)
    if np.any(np.isnan(r) & (a < 0)):
        inv = 1 / np.where(b == 0, np.nan, b)
        odd = np.isclose(inv, np.round(inv)) & (np.mod(np.round(inv), 2) == 1)
        r = np.where(np.isnan(r) & (a < 0) & odd, -np.power(-a, b), r)
    return r if r.ndim else float(r)


ABS_BARS = re.compile(r"\|([^|]*)\|")


def compile_expr(text):
    p = Parser(tokenize(ABS_BARS.sub(r"abs(\1)", text)))
    if not p.t:
        raise ExprError("Empty")
    fn, ti = p.sum()
    if p.i < len(p.t):
        kind, val = p.peek()
        raise ExprError(f"“{val}” is out of place" if kind == "op" else "Something is out of place")
    return Expr(fn, p.names, text, ti)


def split_top(text, chars):
    """Split at any of `chars` outside brackets. Returns [(piece, separator_after_or_None), ...]."""
    out, depth, start, i = [], 0, 0, 0
    while i < len(text):
        c = text[i]
        if c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
        elif depth == 0 and c in chars:
            sep = text[i:i + 2] if text[i:i + 2] in ("<=", ">=") else c
            out.append((text[start:i], sep))
            i += len(sep)
            start = i
            continue
        i += 1
    out.append((text[start:], None))
    return out
