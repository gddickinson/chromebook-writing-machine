"""TI-84 numbers and lists <-> Python floats.

A real number is 9 bytes: sign/type byte (0x80 = negative), exponent byte (0x80 + power of ten), then 14 decimal
digits packed two to a byte (BCD). A list is a 2-byte little-endian count followed by its reals. Complex numbers
are not handled (they read as their real part).
"""
import math
import struct

REAL, LIST, MATRIX, EQU, STRING, PROGRAM, PROT_PROGRAM, PIC = 0, 1, 2, 3, 4, 5, 6, 7
TYPE_NAMES = {0: "number", 1: "list", 2: "matrix", 3: "function", 4: "string", 5: "program", 6: "program (locked)",
              7: "picture", 8: "graph settings", 12: "complex", 13: "complex list", 21: "app variable",
              23: "group", 36: "app"}
LIST_NAMES = {f"L{i}": "L" + chr(0x2080 + i) for i in range(1, 7)}        # L1 is stored as "L₁"
LIST_NAMES.update({"THETA": "\u03b8", "theta": "\u03b8"})


def encode_real(x):
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("the TI-84 can't store infinity or NaN")
    if x == 0:
        return bytes((0, 0x80)) + bytes(7)
    digits, exp = f"{abs(x):.13e}".split("e")
    digits, exp = digits.replace(".", ""), int(exp)
    if not -99 <= exp <= 99:
        raise ValueError("number out of the TI-84's range (1E-99 to 1E99)")
    return bytes((0x80 if x < 0 else 0, 0x80 + exp)) + bytes.fromhex(digits)


def decode_real(b):
    value = float(f"{b[2:9].hex()}e{b[1] - 0x80 - 13}")
    return -value if b[0] & 0x80 else value


def encode_list(xs):
    xs = list(xs)
    if not 1 <= len(xs) <= 999:
        raise ValueError("a TI-84 list holds 1 to 999 numbers")
    return struct.pack("<H", len(xs)) + b"".join(encode_real(x) for x in xs)


def decode_list(data):
    n = struct.unpack("<H", data[:2])[0]
    step = 18 if len(data) >= 2 + 18 * n and n and len(data) != 2 + 9 * n else 9      # complex lists: 2 reals
    return [decode_real(data[2 + i * step:11 + i * step]) for i in range(n)]


def var_name(name):
    """User-facing name -> the name the calculator uses (L1 -> L₁)."""
    return LIST_NAMES.get(name, name)


def show_name(raw):
    """Calculator's name (bytes) -> readable text (L₁ -> L1)."""
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    return "".join(str(ord(c) - 0x2080) if 0x2080 <= ord(c) <= 0x2089 else c for c in text)


def fmt(x):
    """Like the calculator: up to 10 significant digits."""
    if x == int(x) and abs(x) < 1e10:
        return str(int(x))
    return f"{x:.10g}".replace("e+", "E").replace("e-", "E-")
