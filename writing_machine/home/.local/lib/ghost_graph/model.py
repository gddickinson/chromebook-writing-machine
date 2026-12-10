"""A graph: its lines (formulas or data sets), sliders and window. Saved as JSON (to_json / from_json).

Entry: one line of the list. Either text (a formula, parsed by entries.parse_entry) or a data set (data = {"name",
"x", "y", "style": "points" | "line"}), which is shown but not typed. colour indexes COLOURS; on = drawn or not.
Graph.sliders: {letter: {"value", "min", "max"}} for every parameter a line uses (made automatically, default 1,
range -10..10). A line such as "a = 2" sets that slider's value instead.
Graph.env(): {letter: value} to evaluate formulas with.
"""
from entries import parse_entry
from expr import ExprError

COLOURS = [(97, 175, 239), (224, 108, 117), (152, 195, 121), (229, 192, 123), (198, 120, 221), (86, 182, 194),
           (209, 154, 102), (240, 150, 200)]


class Entry:
    def __init__(self, text="", colour=0, on=True, data=None):
        self.text, self.colour, self.on, self.data = text, colour % len(COLOURS), on, data
        self.parsed, self.error = None, ""
        self.parse()

    def parse(self):
        self.parsed, self.error = None, ""
        if self.data is not None or not self.text.strip():
            return
        try:
            self.parsed = parse_entry(self.text)
        except ExprError as e:
            self.error = str(e)
        except (RecursionError, ValueError, ZeroDivisionError, OverflowError):
            self.error = "I can't work that out"

    @property
    def kind(self):
        if self.data is not None:
            return "data"
        return self.parsed.kind if self.parsed else None

    @property
    def rgb(self):
        return COLOURS[self.colour]

    def label(self):
        if self.data is not None:
            d = self.data
            return f"{d['name']}  ({len(d['x'])} points)"
        return self.text

    def to_json(self):
        out = {"text": self.text, "colour": self.colour, "on": self.on}
        if self.data is not None:
            out["data"] = self.data
        return out


class Graph:
    def __init__(self, entries=None, sliders=None, window=None, title="Untitled"):
        self.entries = entries or [Entry("", 0)]
        self.sliders = sliders or {}
        self.window = window or [-10, 10, -10, 10]
        self.title = title
        self.sync_sliders()

    def next_colour(self):
        used = [e.colour for e in self.entries]
        return min(range(len(COLOURS)), key=lambda c: (used.count(c), c))

    def add(self, text="", data=None, at=None):
        e = Entry(text, self.next_colour(), True, data)
        self.entries.insert(len(self.entries) if at is None else at, e)
        self.sync_sliders()
        return e

    def remove(self, entry):
        self.entries.remove(entry)
        if not self.entries:
            self.entries.append(Entry("", 0))
        self.sync_sliders()

    def sync_sliders(self):
        """A slider for every parameter in use; keep the settings of ones that stay."""
        needed = set()
        for e in self.entries:
            if e.parsed:
                needed.update(e.parsed.params)
                if e.parsed.kind == "slider":
                    needed.add(e.parsed.slider)
        for name in needed:
            self.sliders.setdefault(name, {"value": 1.0, "min": -10.0, "max": 10.0})
        for name in list(self.sliders):
            if name not in needed:
                del self.sliders[name]
        for e in self.entries:                       # "a = 2" lines set their slider
            if e.parsed and e.parsed.kind == "slider":
                try:
                    v = e.parsed.parts[0].value()
                    s = self.sliders[e.parsed.slider]
                    s["value"] = v
                    s["min"], s["max"] = min(s["min"], v), max(s["max"], v)
                except ExprError as err:
                    e.error = str(err)

    def slider_owner(self, name):
        """The "a = …" line that sets slider `name`, if any (moving the slider then rewrites that line)."""
        return next((e for e in self.entries if e.parsed and e.parsed.kind == "slider" and e.parsed.slider == name),
                    None)

    def set_slider(self, name, value):
        self.sliders[name]["value"] = value
        owner = self.slider_owner(name)
        if owner:
            owner.text = f"{name} = {value:g}"
            owner.parse()

    def params_of(self, entry):
        """Sliders to show under a line: its own parameters, or its letter for an "a = …" line."""
        if not entry.parsed:
            return []
        if entry.parsed.kind == "slider":
            return [entry.parsed.slider]
        return [p for p in entry.parsed.params if not self.slider_owner(p)]

    def env(self):
        return {k: v["value"] for k, v in self.sliders.items()}

    def visible(self):
        return [e for e in self.entries if e.on and (e.parsed or e.data is not None) and not e.error]

    def to_json(self):
        return {"title": self.title, "entries": [e.to_json() for e in self.entries], "sliders": self.sliders,
                "window": self.window}

    @classmethod
    def from_json(cls, d):
        entries = [Entry(e.get("text", ""), e.get("colour", i), e.get("on", True), e.get("data"))
                   for i, e in enumerate(d.get("entries", []))]
        sliders = {k: {"value": float(v["value"]), "min": float(v["min"]), "max": float(v["max"])}
                   for k, v in d.get("sliders", {}).items()}
        return cls(entries, sliders, list(d.get("window", [-10, 10, -10, 10])), d.get("title", "Untitled"))
