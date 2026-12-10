"""Data: plot numbers from a file, the TI-84 or a sample, and fit a formula to them (like STAT CALC).

Left: sources (sample data sets, CSV/TSV/TXT files under ~/writing, the TI-84's lists L1-L6).
Middle: choose the x and y columns; a summary of y. Right: a preview with the chosen fit, its formula, r² and a note.
"Add to graph" puts the points and the fitted line on the graph; "Fit only" adds just the formula.
DataView(app, rect): press / motion / release / key / text_input / draw / poll (TI-84 thread).
"""
import math
import os

import numpy as np
import pygame

import data as D
from curves import draw_entry
from examples import DATASETS
from fit import KINDS, NAMES, FitError, fit, summary
from model import Entry
from view import View, draw_grid
from widgets import ACCENT, BAD, BG, DIM, FG, GOOD, PANEL, button, fit_text, text

SRC_W, MID_W = 340, 330


class DataView:
    def __init__(self, app, rect):
        self.app, self.rect = app, pygame.Rect(rect)
        self.files, self.table, self.xi, self.yi, self.kind = [], None, 0, 1, "linear"
        self.result, self.error, self.src_scroll, self.hits = None, "", 0, []
        self.ti = D.TIReader()
        self.refresh()
        self.use_sample(DATASETS[0])

    def refresh(self):
        try:
            self.files = D.find_files()
        except OSError:
            self.files = []

    # --- choosing ----------------------------------------------------------------------------
    def use_sample(self, ds):
        self.set_table(D.Table(ds["name"], ds["headers"], [list(map(float, c)) for c in ds["columns"]]))
        self.kind = ds.get("fit", "linear")
        self.refit()

    def use_file(self, path):
        try:
            self.set_table(D.load_table(path))
            self.refit()
        except (OSError, ValueError, UnicodeError) as e:
            self.app.toast(f"Couldn't read {os.path.basename(path)}: {e}", bad=True)

    def use_ti(self):
        lists = self.ti.lists
        names = sorted(lists)
        n = max(len(v) for v in lists.values())
        cols = [list(lists[k]) + [math.nan] * (n - len(lists[k])) for k in names]
        self.set_table(D.Table("TI-84 lists", names, cols))
        self.refit()

    def set_table(self, t):
        self.table = t
        nums = t.numeric()
        self.xi, self.yi = (nums[0], nums[1]) if len(nums) >= 2 else (0, min(1, len(t.columns) - 1))

    def xy(self):
        xs, ys = np.asarray(self.table.columns[self.xi]), np.asarray(self.table.columns[self.yi])
        ok = np.isfinite(xs) & np.isfinite(ys)
        return xs[ok], ys[ok]

    def refit(self):
        self.result, self.error = None, ""
        if not self.table or self.kind == "none":
            return
        xs, ys = self.xy()
        try:
            self.result = fit(self.kind, xs, ys)
        except (FitError, np.linalg.LinAlgError, ValueError, FloatingPointError) as e:
            self.error = str(e) or "That fit doesn't work for these numbers"

    def add_to_graph(self, points=True):
        g = self.app.graph
        if g.entries and len(g.entries) == 1 and not g.entries[0].text and g.entries[0].data is None:
            g.entries.clear()
        added = None
        if points:
            xs, ys = self.xy()
            name = f"{self.table.headers[self.yi]} vs {self.table.headers[self.xi]}"
            added = g.add(data={"name": name, "x": [float(v) for v in xs], "y": [float(v) for v in ys],
                                "style": "points"})
        if self.result:
            g.add(self.result.formula)
        g.sync_sliders()
        self.app.changed()
        self.app.show("Graph")
        if added is not None:
            self.app.plot.fit(only=[added])
            self.app.plot.changed()

    # --- input -------------------------------------------------------------------------------
    def press(self, x, y, finger=None):
        if not self.rect.collidepoint(x, y):
            return False
        for r, kind, payload in self.hits:
            if r.collidepoint(x, y):
                self.act(kind, payload)
                return True
        return True

    def act(self, kind, payload):
        if kind == "sample":
            self.use_sample(payload)
        elif kind == "file":
            self.use_file(payload)
        elif kind == "ti":
            self.ti.read()
        elif kind == "rescan":
            self.refresh()
        elif kind == "x":
            self.xi = payload
            self.refit()
        elif kind == "y":
            self.yi = payload
            self.refit()
        elif kind == "fit":
            self.kind = payload
            self.refit()
        elif kind == "add":
            self.add_to_graph(points=True)
        elif kind == "addfit":
            self.add_to_graph(points=False)

    def motion(self, x, y, finger=None):
        pass

    def release(self, x, y, finger=None):
        pass

    def wheel(self, dy):
        self.src_scroll = max(0, self.src_scroll - dy)

    def key(self, k):
        return False

    def text_input(self, s):
        return False

    def poll(self):
        if self.ti.state in ("done", "error"):
            ok = self.ti.state == "done" and self.ti.lists
            self.app.toast(self.ti.message, bad=not ok)
            if ok:
                self.use_ti()
            self.ti.state = "idle"

    # --- drawing ------------------------------------------------------------------------------
    def draw(self, screen, now):
        r = self.rect
        pygame.draw.rect(screen, BG, r)
        self.hits = []
        self.draw_sources(screen, pygame.Rect(r.x + 10, r.y + 10, SRC_W, r.h - 20))
        if self.table:
            self.draw_columns(screen, pygame.Rect(r.x + SRC_W + 20, r.y + 10, MID_W, r.h - 20))
            self.draw_preview(screen, pygame.Rect(r.x + SRC_W + MID_W + 30, r.y + 10,
                                                  r.w - SRC_W - MID_W - 40, r.h - 20))

    def row(self, screen, rect, label, kind, payload, on=False, sub=""):
        f = self.app.fonts
        pygame.draw.rect(screen, ACCENT if on else PANEL, rect, border_radius=10)
        text(screen, fit_text(f.ui, label, rect.w - 20), f.ui, BG if on else FG, midleft=(rect.x + 12, rect.centery
                                                                                        - (8 if sub else 0)))
        if sub:
            text(screen, fit_text(f.tiny, sub, rect.w - 20), f.tiny, BG if on else DIM,
                 midleft=(rect.x + 12, rect.centery + 12))
        self.hits.append((rect, kind, payload))

    def draw_sources(self, screen, box):
        f = self.app.fonts
        pygame.draw.rect(screen, (26, 29, 36), box, border_radius=12)
        y = box.y + 12
        text(screen, "Sample data", f.title, FG, topleft=(box.x + 12, y))
        y += 38
        name = self.table.name if self.table else ""
        for ds in DATASETS:
            self.row(screen, pygame.Rect(box.x + 8, y, box.w - 16, 50), ds["name"], "sample", ds, ds["name"] == name,
                     ds["about"])
            y += 56
        busy = self.ti.state == "busy"
        self.row(screen, pygame.Rect(box.x + 8, y + 6, box.w - 16, 50),
                 "Reading the TI-84…" if busy else "TI-84 lists (L1–L6)", "ti", None, name == "TI-84 lists",
                 "plug in the calculator and switch it on")
        y += 70
        text(screen, "Your files", f.title, FG, topleft=(box.x + 12, y))
        rb = pygame.Rect(box.right - 98, y - 4, 88, 34)
        button(screen, f, rb, "Rescan", PANEL, font=f.small)
        self.hits.append((rb, "rescan", None))
        y += 40
        if not self.files:
            for line in ("No tables in ~/writing yet. Save a", ".csv file there (a row of names,", "then rows of numbers)."):
                text(screen, line, f.small, DIM, topleft=(box.x + 14, y))
                y += 24
        shown = self.files[self.src_scroll:]
        for path in shown:
            if y + 50 > box.bottom - 8:
                break
            rel = os.path.relpath(path, D.ROOT)
            self.row(screen, pygame.Rect(box.x + 8, y, box.w - 16, 46), os.path.basename(path), "file", path,
                     os.path.basename(path) == name, os.path.dirname(rel))
            y += 52

    def draw_columns(self, screen, box):
        f, t = self.app.fonts, self.table
        pygame.draw.rect(screen, (26, 29, 36), box, border_radius=12)
        text(screen, fit_text(f.title, t.name, box.w - 24), f.title, FG, topleft=(box.x + 12, box.y + 12))
        nums = t.numeric()
        y = box.y + 54
        for label, kind, cur in (("Across (x)", "x", self.xi), ("Up (y)", "y", self.yi)):
            text(screen, label, f.small, DIM, topleft=(box.x + 12, y))
            y += 26
            for i in nums[:8]:
                rr = pygame.Rect(box.x + 8, y, box.w - 16, 38)
                self.row(screen, rr, t.headers[i], kind, i, i == cur)
                y += 42
            y += 8
        xs, ys = self.xy()
        text(screen, f"{t.headers[self.yi]}: {len(ys)} values", f.small, DIM, topleft=(box.x + 12, y))
        y += 28
        for label, value in summary(ys):
            text(screen, label, f.small, FG, topleft=(box.x + 14, y))
            text(screen, value, f.small, FG, topright=(box.right - 14, y))
            y += 24
            if y > box.bottom - 24:
                break

    def draw_preview(self, screen, box):
        f = self.app.fonts
        pygame.draw.rect(screen, (26, 29, 36), box, border_radius=12)
        bw = (box.w - 24 - 3 * 8) // 4
        y = box.y + 10
        for i, k in enumerate(["none"] + KINDS[:7]):
            rr = pygame.Rect(box.x + 12 + (i % 4) * (bw + 8), y + (i // 4) * 46, bw, 40)
            label = "No fit" if k == "none" else NAMES[k].split(" (")[0]
            button(screen, f, rr, label, ACCENT if k == self.kind else PANEL, BG if k == self.kind else FG,
                   font=f.small)
            self.hits.append((rr, "fit", k))
        rr = pygame.Rect(box.x + 12, y + 92, bw * 2 + 8, 40)
        button(screen, f, rr, NAMES["hill"], ACCENT if self.kind == "hill" else PANEL,
               BG if self.kind == "hill" else FG, font=f.small)
        self.hits.append((rr, "fit", "hill"))
        plot = pygame.Rect(box.x + 12, y + 142, box.w - 24, box.h - 142 - 160)
        xs, ys = self.xy()
        if len(xs):
            px, py = (xs.max() - xs.min()) * 0.08 or 1, (ys.max() - ys.min()) * 0.12 or 1
            v = View(plot, xs.min() - px, xs.max() + px, ys.min() - py, ys.max() + py)
            clip = screen.get_clip()
            screen.set_clip(plot)
            draw_grid(screen, v, f.tiny)
            if self.result:
                draw_entry(screen, v, Entry(self.result.formula, 1), {})
            draw_entry(screen, v, Entry(data={"name": "", "x": list(xs), "y": list(ys)}, colour=0), {})
            screen.set_clip(clip)
        ty = plot.bottom + 10
        if self.error:
            text(screen, self.error, f.ui, BAD, topleft=(box.x + 14, ty))
        elif self.result:
            res = self.result
            text(screen, fit_text(f.mono, res.formula, box.w - 28), f.mono, FG, topleft=(box.x + 14, ty))
            good = GOOD if res.r2 > 0.95 else FG
            extra = f"   r = {res.r:.4f}" if res.r is not None else ""
            text(screen, f"r² = {res.r2:.4f}{extra}", f.ui, good, topleft=(box.x + 14, ty + 30))
            if res.note:
                text(screen, fit_text(f.small, res.note, box.w - 28), f.small, DIM, topleft=(box.x + 14, ty + 58))
        ab = pygame.Rect(box.right - 392, box.bottom - 52, 220, 42)
        button(screen, f, ab, "Add to graph", ACCENT, BG)
        self.hits.append((ab, "add", None))
        fb = pygame.Rect(box.right - 162, box.bottom - 52, 150, 42)
        button(screen, f, fb, "Fit only", PANEL, enabled=self.result is not None)
        if self.result:
            self.hits.append((fb, "addfit", None))
