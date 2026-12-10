"""Reading history, saved articles and settings, kept in ~/.local/share/wiki_reader/state.json."""
import json, os, time

STATE = os.path.expanduser("~/.local/share/wiki_reader/state.json")
MAX_RECENT = 60


class Store:
    def __init__(self):
        try:
            self.data = json.load(open(STATE))
        except (OSError, ValueError):
            self.data = {}
        self.data.setdefault("recent", [])        # [{"path", "title", "when"}], newest first
        self.data.setdefault("saved", [])         # [{"path", "title"}]
        self.data.setdefault("theme", "Dark")
        self.data.setdefault("zoom", 1.0)

    def save(self):
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        json.dump(self.data, open(tmp, "w"), indent=1)
        os.replace(tmp, STATE)

    def visited(self, path, title):
        recent = [r for r in self.data["recent"] if r["path"] != path]
        self.data["recent"] = [{"path": path, "title": title, "when": time.time()}] + recent[:MAX_RECENT - 1]
        self.save()

    def is_saved(self, path):
        return any(s["path"] == path for s in self.data["saved"])

    def toggle_saved(self, path, title):
        if self.is_saved(path):
            self.data["saved"] = [s for s in self.data["saved"] if s["path"] != path]
        else:
            self.data["saved"].insert(0, {"path": path, "title": title})
        self.save()
        return self.is_saved(path)

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
        self.save()
