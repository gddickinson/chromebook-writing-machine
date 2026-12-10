"""Calculator arithmetic: a small, safe expression parser (no eval).

evaluate(text, degrees=True, ans=0) -> float, or raises CalcError with a plain-English message.
Understands: + − × ÷ (also + - * /), ^ (power, right to left), unary minus, postfix ! (factorial)
and % (per cent), brackets (missing closing brackets are added), implicit multiplication
(2π, 3(4+1), (2)(3), 2sin 30), numbers like 1.5e-3, constants π pi e Ans, and the functions
sin cos tan asin acos atan sinh cosh tanh ln log log2 sqrt √ cbrt exp abs round floor ceil.
fmt(x) shows a result nicely (up to 12 significant digits, thousands separators).
"""
import math
import re

FUNCS = {
    "sin": None, "cos": None, "tan": None, "asin": None, "acos": None, "atan": None,   # angle-aware, below
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "ln": math.log, "log": math.log10,
    "log2": math.log2, "sqrt": math.sqrt, "√": math.sqrt, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
    "exp": math.exp, "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
}
CONSTS = {"π": math.pi, "pi": math.pi, "e": math.e}
TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|(log2|[A-Za-zπ]+|√)|(\*\*|[-+*/^()!%×÷−]))")


class CalcError(Exception):
    pass


def tokenize(text):
    text = text.replace("×", "*").replace("÷", "/").replace("−", "-").replace(",", "")
    pos, out = 0, []
    while pos < len(text):
        if text[pos:].strip() == "":
            break
        m = TOKEN.match(text, pos)
        if not m:
            raise CalcError(f"I don't understand “{text[pos:].strip()[:8]}”")
        num, name, op = m.groups()
        if num is not None:
            out.append(("num", float(num)))
        elif name is not None:
            out.extend(split_name(name))
        else:
            out.append(("op", "^" if op == "**" else op))
        pos = m.end()
    return out


def split_name(name):
    """'2πsin' style runs: split known names greedily ('pie' -> pi, e)."""
    names = sorted(list(FUNCS) + list(CONSTS) + ["Ans", "ans"], key=len, reverse=True)
    out, rest = [], name
    while rest:
        hit = next((n for n in names if rest.startswith(n)), None)
        if not hit:
            raise CalcError(f"Unknown name “{rest}”")
        out.append(("func", hit) if hit in FUNCS else ("name", hit))
        rest = rest[len(hit):]
    return out


class Parser:
    def __init__(self, tokens, degrees, ans):
        self.t, self.i, self.degrees, self.ans = tokens, 0, degrees, ans

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek(); self.i += 1
        return tok

    def parse(self):
        if not self.t:
            raise CalcError("Nothing to calculate")
        v = self.sum()
        if self.i < len(self.t):
            raise CalcError("Something is out of place")
        return v

    def sum(self):
        v = self.product()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            v = v + self.product() if op == "+" else v - self.product()
        return v

    def starts_value(self):
        kind, val = self.peek()
        return kind in ("num", "name", "func") or (kind == "op" and val == "(")

    def product(self):
        v = self.unary()
        while True:
            kind, val = self.peek()
            if kind == "op" and val in "*/":
                self.take()
                r = self.unary()
                if val == "/" and r == 0:
                    raise CalcError("Can't divide by zero")
                v = v * r if val == "*" else v / r
            elif self.starts_value():              # implicit multiplication: 2π, 3(4), (2)(3)
                v = v * self.unary()
            else:
                return v

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take(); return -self.unary()
        if self.peek() == ("op", "+"):
            self.take(); return self.unary()
        return self.power()

    def power(self):
        base = self.postfix()
        if self.peek() == ("op", "^"):
            self.take()
            exp = self.unary()                     # right to left: 2^3^2 = 2^9
            try:
                r = base ** exp
            except OverflowError:
                raise CalcError("Too big")
            if isinstance(r, complex):
                raise CalcError("No real answer")
            return r
        return base

    def postfix(self):
        v = self.atom()
        while self.peek() in (("op", "!"), ("op", "%")):
            if self.take()[1] == "%":
                v = v / 100
            else:
                if v < 0 or v != int(v) or v > 170:
                    raise CalcError("Factorial needs a whole number 0–170")
                v = float(math.factorial(int(v)))
        return v

    def atom(self):
        kind, val = self.take()
        if kind == "num":
            return val
        if kind == "name":
            return self.ans if val in ("Ans", "ans") else CONSTS[val]
        if kind == "op" and val == "(":
            v = self.sum()
            if self.peek() == ("op", ")"):
                self.take()
            return v                               # a missing ")" at the end is forgiven
        if kind == "func":
            arg = self.power() if self.peek() != ("op", "(") else self.atom()
            return self.call(val, arg)
        raise CalcError("Something is missing" if kind is None else "Something is out of place")

    def call(self, name, x):
        to_rad = math.radians if self.degrees else (lambda a: a)
        from_rad = math.degrees if self.degrees else (lambda a: a)
        try:
            if name in ("sin", "cos", "tan"):
                if name == "tan" and self.degrees and abs((x - 90) % 180) < 1e-12:
                    raise CalcError("tan is undefined there")
                r = getattr(math, name)(to_rad(x))
                return 0.0 if abs(r) < 1e-15 else r
            if name in ("asin", "acos", "atan"):
                return from_rad(getattr(math, name)(x))
            return float(FUNCS[name](x))
        except ValueError:
            raise CalcError(f"{name} can't take {fmt(x)}")
        except OverflowError:
            raise CalcError("Too big")


def evaluate(text, degrees=True, ans=0.0):
    v = Parser(tokenize(text), degrees, ans).parse()
    if math.isinf(v) or math.isnan(v):
        raise CalcError("Too big" if math.isinf(v) else "No answer")
    return v


def fmt(x):
    if x == 0:
        return "0"
    if abs(x) >= 1e15 or abs(x) < 1e-9:
        m, e = f"{x:.10e}".split("e")
        return f"{m.rstrip('0').rstrip('.')} × 10^{int(e)}"
    s = f"{x:.12g}"
    if "e" in s:
        s = f"{x:.12f}".rstrip("0").rstrip(".")
    whole, _, frac = s.partition(".")
    sign = "-" if whole.startswith("-") else ""
    whole = f"{int(whole.lstrip('-')):,}"
    return sign + whole + ("." + frac if frac else "")
