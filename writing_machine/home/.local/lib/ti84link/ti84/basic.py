"""TI-BASIC text <-> TI-84 Plus program tokens, using the table in tokens.py.

compile_basic(source) -> program variable data (length word + tokens). Lines starting with "# " are comments
(kept only in the .bas file). A "-" where a value is expected becomes the negative sign. Unknown tokens read from
the calculator come out as [?hex] and go back unchanged.
decode(data) -> source text.
"""
import re
import struct

from .tokens import LEAD_BYTES, ONE_BYTE, TEXT, TWO_BYTE

_BY_LENGTH = sorted(TEXT, key=len, reverse=True)
_EXPECT_VALUE = ("(", ",", " ", "->", "=", "<", ">", "+", "-", "*", "/", "^", "{", "[", "~", "\n", ":")


class BasicError(ValueError):
    """line counts from 1 in the source as written (notes and blank lines included)."""

    def __init__(self, line, msg):
        super().__init__(f"line {line}: {msg}")
        self.line = line


def compile_basic(source):
    kept = [(n, l.rstrip("\r").lstrip()) for n, l in enumerate(source.replace("\t", " ").splitlines(), 1)
            if not l.startswith("# ") and l.strip() != "#"]
    while kept and not kept[0][1]:
        kept.pop(0)
    while kept and not kept[-1][1]:
        kept.pop()
    text = "\n".join(l for _, l in kept)
    out, i, quoted, prev, line = bytearray(), 0, False, "\n", 0
    while i < len(text):
        m = re.match(r"\[\?([0-9a-f]{2,4})\]", text[i:]) if not quoted else None
        if m:                                              # a token this table does not know, kept as it was
            out += bytes.fromhex(m.group(1)); i += m.end(); prev = "x"
            continue
        if quoted:
            tok = text[i] if text[i] in TEXT else None
        else:
            tok = next((t for t in _BY_LENGTH if text.startswith(t, i)), None)
        if tok is None:
            raise BasicError(kept[line][0], f"can't understand {text[i:i + 12]!r}")
        code = TEXT[tok]
        if not quoted and tok.islower() and len(tok) == 1 and (prev.islower() and len(prev) == 1
                                                                or text[i + 1:i + 2].isalpha()):
            word = re.match(r"[A-Za-z]+", text[i - (len(prev) == 1 and prev.isalpha()):]).group(0)
            raise BasicError(kept[line][0], f"no command called {word!r} (check the spelling and capitals)")
        if tok == "-" and not quoted and prev.endswith(_EXPECT_VALUE):
            code = 0xB0                                     # negative sign
        if tok == '"':
            quoted = not quoted
        elif tok == "\n":
            quoted, line = False, line + 1
        elif tok == "->":
            quoted = False                                  # "->" ends an unclosed string, as on the calculator
        out += code.to_bytes(2 if code > 0xFF else 1, "big")
        prev = tok
        i += len(tok)
    return struct.pack("<H", len(out)) + bytes(out)


def decode(data):
    """Program or string data (length word + tokens) -> text."""
    body, out, i = data[2:2 + struct.unpack("<H", data[:2])[0]], [], 0
    while i < len(body):
        if body[i] in LEAD_BYTES and i + 1 < len(body):
            code, width = int.from_bytes(body[i:i + 2], "big"), 2
            text = TWO_BYTE.get(code)
        else:
            code, width = body[i], 1
            text = ONE_BYTE.get(code)
        if text == "~":
            text = "-"
        out.append(text if text is not None else f"[?{body[i:i + width].hex()}]")
        i += width
    return "".join(out)
