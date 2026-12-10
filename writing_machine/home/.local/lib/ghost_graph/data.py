"""Where data comes from: CSV/TSV files in ~/writing, and the lists L1-L6 on a plugged-in TI-84.

find_files() -> [path]: .csv, .tsv and .txt tables under ~/writing (not .git or exports), newest first.
load_table(path) -> Table: column names and numeric columns (cells that aren't numbers become NaN; a first row of
words is taken as the header; comma, tab, semicolon or spaces between columns).
TIReader: reads L1-L6 in a thread (the USB link can take seconds); .state, .lists, .message.
"""
import csv
import math
import os
import sys
import threading

ROOT = os.path.expanduser("~/writing")
SKIP_DIRS = {".git", "exports", "templates", "portraits", "drawings"}
SUFFIXES = (".csv", ".tsv", ".txt")
MAX_ROWS = 5000


class Table:
    def __init__(self, name, headers, columns):
        self.name, self.headers, self.columns = name, headers, columns

    def numeric(self):
        """Indexes of columns with at least two numbers."""
        return [i for i, c in enumerate(self.columns) if sum(math.isfinite(v) for v in c) >= 2]


def find_files(root=None):
    root = root or ROOT                       # looked up at call time, so tests can point ROOT elsewhere
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            if f.lower().endswith(SUFFIXES) and not f.startswith("."):
                out.append(os.path.join(d, f))
    out.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return [p for p in out if _looks_tabular(p)]


def _looks_tabular(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(4000)
    except OSError:
        return False
    rows = [r for r in head.splitlines()[:8] if r.strip()]
    if len(rows) < 2:
        return False
    numbers = sum(_num(cell) is not None for r in rows[1:] for cell in _split(r))
    return numbers >= 2


def _num(cell):
    try:
        v = float(cell.strip().replace("−", "-"))
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def _split(row, delim=None):
    if delim:
        return next(csv.reader([row], delimiter=delim))
    for d in (",", "\t", ";"):
        if d in row:
            return next(csv.reader([row], delimiter=d))
    return row.split()


def load_table(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")][:MAX_ROWS + 1]
    if not lines:
        raise ValueError("The file is empty")
    sample = "\n".join(lines[:20])
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",\t;").delimiter
    except csv.Error:
        delim = None
    rows = [_split(l, delim) for l in lines] if delim else [l.split() for l in lines]
    width = max(len(r) for r in rows)
    first = rows[0]
    has_header = sum(_num(c) is None for c in first) > len(first) / 2
    headers = [c.strip() or f"column {i + 1}" for i, c in enumerate(first)] if has_header else []
    headers += [f"column {i + 1}" for i in range(len(headers), width)]
    body = rows[1:] if has_header else rows
    cols = [[] for _ in range(width)]
    for r in body:
        for i in range(width):
            v = _num(r[i]) if i < len(r) else None
            cols[i].append(math.nan if v is None else v)
    return Table(os.path.basename(path), headers, cols)


class TIReader:
    """Reads (or sends) TI-84 lists on a thread. state: idle | busy | done | error."""

    def __init__(self):
        self.state, self.lists, self.message, self.lock = "idle", {}, "", threading.Lock()

    @staticmethod
    def _driver():
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(here, "ti84link")
        if path not in sys.path:
            sys.path.append(path)
        from ti84.calc import Calc                        # noqa: E402 (needs python3-usb)
        from ti84 import values as V
        return Calc, V

    def read(self):
        if self.state == "busy":
            return
        self.state, self.message = "busy", "Reading the TI-84's lists…"
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            Calc, V = self._driver()
            with Calc() as c:
                names = {V.show_name(v["name"]) for v in c.list_vars() if v["type"] == V.LIST}
                lists = {n: c.get_list(n) for n in sorted(names) if n.startswith("L")}
            with self.lock:
                self.lists = {k: v for k, v in lists.items() if v}
                self.state = "done"
                self.message = (f"Read {len(self.lists)} lists from the TI-84" if self.lists
                                else "The TI-84's lists are empty")
        except Exception as e:                            # noqa: BLE001 (USB errors come in many kinds)
            self.state, self.message = "error", _plain(e)


def _plain(e):
    s = str(e)
    if "not found" in s or "No module" in s or isinstance(e, ImportError):
        return "No TI-84 found: plug it in and switch it on"
    return f"TI-84: {s}"[:120]
