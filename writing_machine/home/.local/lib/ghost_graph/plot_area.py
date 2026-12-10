"""The graph itself: drawing every visible line, and touching it.

Drag to move; pinch (two fingers) or the mouse wheel to zoom; + and − buttons; Home = −10..10; Square = round
circles; Fit = fit the curves' heights (or the data) into the window.
Tap a line to trace it: a dot follows your finger with x, y (and the slope for y = f(x)). Tap a marked point
(roots, highest/lowest points, crossings) to read it. Points on/off shows or hides those marks.
Area: tap two places on a y = f(x) line; the area under it between them is shaded and its size shown.
"""
import math
import time

import numpy as np
import pygame

from analysis import area, nearest, slope, special_points
from curves import draw_entry, eval_function, sample
from view import View, draw_grid
from widgets import ACCENT, BG, DIM, FG, PANEL, WARN, button, text

BUTTONS = ["+", "−", "Home", "Square", "Fit", "Points", "Area"]


def g(v):
    if not math.isfinite(v):
        return "undefined"
    return "0" if abs(v) < 1e-10 else f"{v:.6g}"


class PlotArea:
    def __init__(self, app, rect):
        self.app, self.rect = app, pygame.Rect(rect)
        self.view = View(self.rect, *app.graph.window)
        self.show_points, self.area_mode = True, False
        self.trace = None              # (entry, x, y)
        self.picked = None             # a special Point
        self.area_ends, self.area_entry = [], None
        self.points, self.points_key, self.moved_at, self.points_structure = [], None, 0.0, -1
        self.fingers, self.drag, self.pinch = {}, None, None
        bw, x = 76, self.rect.right - 84
        self.buttons = [(pygame.Rect(x, self.rect.y + 10 + i * 52, bw, 44), label) for i, label in enumerate(BUTTONS)]

    def reset_view(self, window):
        self.view.set(*window)
        self.trace = self.picked = None
        self.area_ends = []

    def changed(self):
        self.app.graph.window = self.view.bounds()
        self.moved_at = time.time()
        if getattr(self.app, "dirty_at", 0) is None:
            self.app.dirty_at = self.moved_at             # the window is saved too

    # --- input --------------------------------------------------------------------------------
    def press(self, x, y, finger=None):
        if not self.rect.collidepoint(x, y):
            return False
        for rect, label in self.buttons:
            if rect.collidepoint(x, y):
                self.button(label)
                return True
        if finger is not None:
            self.fingers[finger] = (x, y)
            if len(self.fingers) == 2:
                (ax, ay), (bx, by) = self.fingers.values()
                self.pinch = (math.hypot(ax - bx, ay - by), self.view.bounds())
                self.drag = None
                return True
        self.drag = (x, y, x, y, False)
        return True

    def motion(self, x, y, finger=None):
        if finger is not None and finger in self.fingers:
            self.fingers[finger] = (x, y)
            if len(self.fingers) == 2 and self.pinch:
                (ax, ay), (bx, by) = self.fingers.values()
                d0, bounds = self.pinch
                d = math.hypot(ax - bx, ay - by)
                if d0 > 20 and d > 20:
                    self.view.set(*bounds)
                    self.view.zoom(d / d0, (ax + bx) / 2, (ay + by) / 2)
                    self.changed()
                return
        if not self.drag:
            return
        x0, y0, lx, ly, moved = self.drag
        if not moved and math.hypot(x - x0, y - y0) < 10:
            return
        if self.trace and not moved and math.hypot(x0 - self.view.sx(self.trace[1]), y0 - self.view.sy(self.trace[2])) < 30:
            self.drag = (x0, y0, x, y, "trace")           # dragging the trace dot moves it along its line
        if self.drag[4] == "trace":
            self.trace_at(x, y, keep=True)
            self.drag = (x0, y0, x, y, "trace")
            return
        self.view.pan(x - lx, y - ly)
        self.drag = (x0, y0, x, y, True)
        self.changed()

    def release(self, x, y, finger=None):
        if finger is not None:
            self.fingers.pop(finger, None)
            if self.pinch:
                if not self.fingers:
                    self.pinch = None
                self.drag = None
                return
        d, self.drag = self.drag, None
        if d and not d[4]:
            self.tap(x, y)

    def wheel(self, dy, x, y):
        if self.rect.collidepoint(x, y):
            self.view.zoom(1.25 ** dy, x, y)
            self.changed()

    def tap(self, x, y):
        if self.show_points:
            for p in self.shown_points():
                if math.hypot(self.view.sx(p.x) - x, self.view.sy(p.y) - y) < 18:
                    self.picked, self.trace = p, None
                    return
        self.picked = None
        self.trace_at(x, y)
        if self.area_mode and self.trace and self.trace[0].parsed and self.trace[0].parsed.kind == "function":
            e = self.trace[0]
            if self.area_entry is not e or len(self.area_ends) == 2:
                self.area_entry, self.area_ends = e, []
            self.area_ends.append(self.trace[1])

    def shown_points(self):
        """Marks for the traced line; for all lines only while there are few enough to read."""
        if self.trace:
            return [p for p in self.points if self.trace[0] in p.entries]
        return self.points if len(self.points) <= 16 else []

    def trace_at(self, x, y, keep=False):
        env = self.app.graph.env()
        if keep and self.trace and self.trace[0].parsed and self.trace[0].parsed.kind == "function":
            e = self.trace[0]
            wx = self.view.wx(x)
            self.trace = (e, wx, float(eval_function(e, np.array([wx]), env)[0]))
            return
        lines = [e for e in self.app.graph.visible() if e.data is not None or e.parsed.kind not in ("slider", "region")]
        self.trace = nearest(lines, self.view, env, x, y)

    def key(self, k):
        step = {pygame.K_LEFT: (60, 0), pygame.K_RIGHT: (-60, 0), pygame.K_UP: (0, 60), pygame.K_DOWN: (0, -60)}
        if k not in step:
            return False                       # + and − zoom through text_input (every keyboard types them)
        self.view.pan(*step[k])
        self.changed()
        return True

    def zoom_key(self, ch):
        self.view.zoom(1.5 if ch == "+" else 1 / 1.5)
        self.changed()

    def button(self, label):
        v = self.view
        if label == "+":
            v.zoom(1.5)
        elif label == "−":
            v.zoom(1 / 1.5)
        elif label == "Home":
            v.standard()
        elif label == "Square":
            v.square()
        elif label == "Fit":
            self.fit()
        elif label == "Points":
            self.show_points = not self.show_points
        elif label == "Area":
            self.area_mode = not self.area_mode
            self.area_ends = []
            self.app.toast("Area: tap a y = … line at two places" if self.area_mode else "Area off")
        self.changed()

    def fit(self, only=None):
        """Fit the window's height to the lines in view (data: fit everything). only: just these entries."""
        env, xs_all, ys_all = self.app.graph.env(), [], []
        for e in (only if only is not None else self.app.graph.visible()):
            if e.data is not None:
                xs_all += list(e.data["x"])
                ys_all += list(e.data["y"])
            elif e.parsed.kind in ("function", "polar", "parametric", "points", "xfunction"):
                for xs, ys in sample(e, self.view, env, steps=600):
                    if e.parsed.kind != "function":
                        xs_all += list(xs)
                    ys_all += list(ys)
        ys = np.asarray([v for v in ys_all if math.isfinite(v)])
        if not len(ys):
            return
        lo, hi = np.percentile(ys, [1, 99]) if len(ys) > 50 else (ys.min(), ys.max())
        pad = (hi - lo) * 0.08 or 1.0
        xmin, xmax = self.view.xmin, self.view.xmax
        xs = np.asarray([v for v in xs_all if math.isfinite(v)])
        if len(xs):
            xpad = (xs.max() - xs.min()) * 0.08 or 1.0
            xmin, xmax = xs.min() - xpad, xs.max() + xpad
        self.view.set(xmin, xmax, lo - pad, hi + pad)

    # --- drawing ------------------------------------------------------------------------------
    def draw(self, screen, now, chrome=True):
        """chrome=False: for a saved picture (no buttons or readout; a legend instead)."""
        f, graph = self.app.fonts, self.app.graph
        env = graph.env()
        clip = screen.get_clip()
        screen.set_clip(self.rect)
        draw_grid(screen, self.view, f.tiny)
        if len(self.area_ends) == 2 and self.area_entry in graph.entries:
            self.draw_area(screen, env)
        hl = self.trace[0] if self.trace else None
        for e in graph.visible():
            try:
                draw_entry(screen, self.view, e, env, highlight=e is hl)
            except (ValueError, TypeError, OverflowError, ZeroDivisionError, KeyError):
                pass
        if self.show_points and chrome:
            key = (tuple(self.view.bounds()), self.app.version)
            edited = self.points_structure != self.app.structure          # typed changes: at once
            if key != self.points_key and (now - self.moved_at > 0.3 or edited):
                self.points, self.points_key = special_points(graph.visible(), self.view, env), key
                self.points_structure = self.app.structure
            for p in self.shown_points():
                c = (self.view.sx(p.x), self.view.sy(p.y))
                pygame.draw.circle(screen, BG, c, 6)
                pygame.draw.circle(screen, DIM if p is not self.picked else FG, c, 6, 2)
        if not chrome:
            self.draw_legend(screen, graph)
            screen.set_clip(clip)
            return
        self.draw_readout(screen, env)
        screen.set_clip(clip)
        for rect, label in self.buttons:
            on = (label == "Points" and self.show_points) or (label == "Area" and self.area_mode)
            button(screen, f, rect, label, ACCENT if on else PANEL, BG if on else FG, font=f.small)

    def draw_legend(self, screen, graph):
        f = self.app.fonts
        rows = [(e.rgb, e.label()) for e in graph.visible() if not (e.parsed and e.parsed.kind == "slider")]
        rows += [(DIM, f"{k} = {v['value']:.4g}") for k, v in graph.sliders.items()]
        if not rows:
            return
        w = min(self.rect.w - 40, max(f.mono_small.size(t)[0] for _, t in rows) + 50)
        box = pygame.Rect(self.rect.x + 14, self.rect.y + 14, w, 26 * len(rows) + 16)
        pygame.draw.rect(screen, (26, 29, 36), box, border_radius=10)
        for i, (c, t) in enumerate(rows):
            y = box.y + 21 + 26 * i
            pygame.draw.line(screen, c, (box.x + 12, y), (box.x + 32, y), 4)
            text(screen, t, f.mono_small, FG, midleft=(box.x + 40, y))

    def draw_area(self, screen, env):
        a, b = sorted(self.area_ends)
        e = self.area_entry
        xs = np.linspace(a, b, 400)
        ys = eval_function(e, xs, env)
        top = [(self.view.sx(x), self.view.sy(y)) for x, y in zip(xs, ys) if math.isfinite(y)]
        if len(top) > 1:
            y0 = self.view.sy(0)
            poly = top + [(top[-1][0], y0), (top[0][0], y0)]
            layer = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            pygame.draw.polygon(layer, e.rgb + (70,), [(max(-5000, min(5000, x)), max(-5000, min(5000, y)))
                                                       for x, y in poly])
            screen.blit(layer, (0, 0))

    def draw_readout(self, screen, env):
        f = self.app.fonts
        lines, colour = [], FG
        if self.picked:
            p = self.picked
            lines = [f"{p.describe()}:  x = {g(p.x)},  y = {g(p.y)}"]
            colour = p.colour
        elif self.trace:
            e, x, y = self.trace
            colour = e.rgb
            c = (self.view.sx(x), self.view.sy(y))
            pygame.draw.circle(screen, FG, c, 9)
            pygame.draw.circle(screen, e.rgb, c, 6)
            s = f"x = {g(x)},  y = {g(y)}"
            if e.parsed and e.parsed.kind == "function":
                s += f",  slope = {g(slope(e, x, env))}"
            lines = [s]
        if self.area_mode and len(self.area_ends) == 2 and self.area_entry:
            a, b = sorted(self.area_ends)
            lines.append(f"Area from x = {g(a)} to {g(b)}:  {g(area(self.area_entry, a, b, env))}"
                         "   (below the x axis counts as minus)")
        elif self.area_mode:
            lines.append("Area: tap a y = … line at two places" if not self.area_ends
                         else f"From x = {g(self.area_ends[0])}: now tap the other end")
        if not lines:
            return
        h = 34 * len(lines) + 14
        box = pygame.Rect(self.rect.x + 12, self.rect.bottom - h - 12, min(self.rect.w - 130, 760), h)
        pygame.draw.rect(screen, (30, 34, 44), box, border_radius=12)
        pygame.draw.rect(screen, colour, box, 2, border_radius=12)
        for i, l in enumerate(lines):
            text(screen, l, f.ui, WARN if i and self.area_mode else FG, midleft=(box.x + 16, box.y + 24 + 34 * i))
