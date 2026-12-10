"""The calculator's paper tape: past sums, newest first, kept in ~/.local/share/calculator/history.json."""
import json, os

STORE = os.path.expanduser("~/.local/share/calculator/history.json")
KEEP = 100


def load():
    try:
        return json.load(open(STORE))[:KEEP]
    except (OSError, ValueError):
        return []


def save(entries):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    tmp = STORE + ".tmp"
    json.dump(entries[:KEEP], open(tmp, "w"), indent=0)
    os.replace(tmp, STORE)


def add(entries, expr, value, shown):
    entries.insert(0, {"expr": expr, "value": value, "shown": shown})
    save(entries)
    return entries
