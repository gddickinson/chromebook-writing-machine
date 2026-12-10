"""The program library: TI-BASIC text files (.bas).

Two places: the ready-made programs in ~/.local/share/ti84link/programs (come with the app), and George's own in
~/writing/ti84 (backed up). A file named NAME.bas becomes program NAME on the calculator. Its first lines may be
comments the calculator never sees:
    # TITLE: Prime factors
    # ABOUT: what it does, how to use it (several ABOUT lines are joined)
Editing a ready-made program saves your copy in ~/writing/ti84, which then wins over the ready-made one.
"""
import os
import re
from dataclasses import dataclass, field

BUILT_IN = os.path.expanduser("~/.local/share/ti84link/programs")
MINE = os.path.expanduser("~/writing/ti84")
NAME_RE = re.compile(r"^[A-Z][A-Z0-9]{0,7}$")


@dataclass
class Program:
    name: str
    path: str = ""
    mine: bool = False
    title: str = ""
    about: str = ""
    source: str = field(default="", repr=False)


def good_name(name):
    """Calculator program names: 1 to 8 capital letters or digits, starting with a letter."""
    return bool(NAME_RE.match(name))


def parse(path, mine):
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    name = os.path.splitext(os.path.basename(path))[0].upper()
    title = re.search(r"^# TITLE:\s*(.+)$", source, re.M)
    about = " ".join(m.strip() for m in re.findall(r"^# ABOUT:\s*(.+)$", source, re.M))
    return Program(name, path, mine, title.group(1).strip() if title else name.title(), about, source)


def load():
    """All programs, sorted by name; your own copy replaces a ready-made one of the same name."""
    found = {}
    for folder, mine in ((BUILT_IN, False), (MINE, True)):
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.lower().endswith(".bas") and good_name(fn[:-4].upper()):
                prog = parse(os.path.join(folder, fn), mine)
                found[prog.name] = prog
    return [found[k] for k in sorted(found)]


def save(name, source):
    """Save to ~/writing/ti84/NAME.bas; returns the path."""
    os.makedirs(MINE, exist_ok=True)
    path = os.path.join(MINE, name + ".bas")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(source.rstrip("\n") + "\n")
    os.replace(tmp, path)
    return path


def header(title, about=""):
    lines = [f"# TITLE: {title}"]
    if about:
        lines.append(f"# ABOUT: {about}")
    return "\n".join(lines) + "\n"
