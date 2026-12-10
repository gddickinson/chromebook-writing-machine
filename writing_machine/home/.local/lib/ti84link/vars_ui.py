"""Numbers & lists: the TI-84's letters (A-Z, θ) and lists L1-L6, read over the link.

Tap a list to see its numbers, a summary (count, mean, standard deviation, smallest, median, largest) and a chart:
the values in order and a histogram. With L1 and L2 the same length, the chart can show L2 against L1 with the
straight line of best fit. Copy to calculator hands a value to the Chromebook calculator's tape.
"""
import math
import statistics as st

import pygame

import theme as T
from ti84.values import LIST, REAL, fmt, show_name

LETTERS = [chr(65 + i) for i in range(26)] + ["θ"]


class VarsScreen:
    def __init__(self, app):
        self.app, self.screen, self.fonts, self.link = app, app.screen, app.fonts, app.link
        self.w, self.h = self.screen.get_size()
        self.numbers, self.lists, self.busy = {}, {}, ""
        self.chosen, self.mode = None, "values"         # mode: values | scatter
        self.grid = pygame.Rect(12, T.BAR_H + 52, 470, 300)
        self.list_box = pygame.Rect(12, self.grid.bottom + 56, 470, self.h - self.grid.bottom - 68)
        self.chart = pygame.Rect(496, T.BAR_H + 10, self.w - 508, self.h - T.BAR_H - 22)
        self.hits = []

    def entered(self):
        self.refresh()

    def refresh(self):
        self.busy = "Reading…"

        def job(c):
            nums, lists = {}, {}
            for v in c.list_vars():
                name = show_name(v["name"])
                if v["type"] == REAL and (name in LETTERS):
                    nums[name] = c.get_real(name if name != "θ" else "THETA")
                elif v["type"] == LIST and name in {f"L{i}" for i in range(1, 7)}:
                    lists[name] = c.get_list(name)
            return nums, lists

        def done(result, error):
            self.busy = ""
            if error:
                self.app.toast(error)
                return
            self.numbers, self.lists = result
            if self.chosen not in self.lists:
                self.chosen = next((n for n in sorted(self.lists) if self.lists[n]), None)
        self.link.do(job, done)

    # --- events ---------------------------------------------------------------------------------------
    def tap(self, x, y):
        for rect, fn in self.hits:
            if rect.collidepoint(x, y):
                fn()
                return

    def key(self, e):
        pass

    # --- drawing --------------------------------------------------------------------------------------
    def draw(self, now):
        s, f = self.screen, self.fonts
        self.hits = []
        T.text(s, "Numbers", f.title, T.FG, bottomleft=(16, self.grid.y - 10))
        r = pygame.Rect(self.grid.right - 100, self.grid.y - 44, 100, 36)
        T.button(s, f, r, "Refresh", T.PANEL, font=f.small)
        self.hits.append((r, self.refresh))
        pygame.draw.rect(s, (28, 31, 38), self.grid, border_radius=12)
        cw, ch = (self.grid.w - 12) // 3, (self.grid.h - 12) // 9
        for i, name in enumerate(LETTERS):
            cell = pygame.Rect(self.grid.x + 6 + (i // 9) * cw, self.grid.y + 6 + (i % 9) * ch, cw - 4, ch - 2)
            val = self.numbers.get(name)
            T.text(s, name, f.ui, T.ACCENT, midleft=(cell.x + 8, cell.centery))
            shown = fmt(val) if val is not None else "–"
            T.text(s, shown if len(shown) < 12 else f"{val:.4g}", f.ui, T.FG if val is not None else T.DIM,
                   midright=(cell.right - 8, cell.centery))
            if val is not None:
                self.hits.append((cell, lambda v=val, n=name: self.copy(n, v)))
        T.text(s, "Tap a number to put it on the Chromebook calculator's tape.", f.tiny, T.DIM,
               topleft=(16, self.grid.bottom + 6))
        T.text(s, "Lists", f.title, T.FG, bottomleft=(16, self.list_box.y - 10))
        pygame.draw.rect(s, (28, 31, 38), self.list_box, border_radius=12)
        lw = (self.list_box.w - 12) // 6
        for i in range(6):
            name = f"L{i + 1}"
            r = pygame.Rect(self.list_box.x + 6 + i * lw, self.list_box.y + 6, lw - 6, 60)
            n = len(self.lists.get(name, []))
            on = name == self.chosen
            pygame.draw.rect(s, T.ACCENT if on else T.PANEL, r, border_radius=8)
            T.text(s, name, f.ui, T.BG if on else T.FG, center=(r.centerx, r.y + 20))
            T.text(s, f"{n} items" if n else "empty", f.tiny, T.BG if on else T.DIM, center=(r.centerx, r.y + 44))
            if n:
                self.hits.append((r, lambda nm=name: self.choose(nm)))
        self.draw_summary(pygame.Rect(self.list_box.x + 12, self.list_box.y + 78, self.list_box.w - 24,
                                      self.list_box.h - 90))
        self.draw_chart()
        if self.busy:
            T.text(s, self.busy, f.small, T.WARN, bottomright=(self.grid.right - 110, self.grid.y - 16))

    def choose(self, name):
        self.chosen = name

    def copy(self, name, value):
        import tape_bridge
        tape_bridge.add(f"TI-84 {name}", value)
        self.app.toast(f"{name} = {fmt(value)} is on the calculator's tape.", good=True)

    def draw_summary(self, box):
        s, f = self.screen, self.fonts
        xs = self.lists.get(self.chosen) or []
        if not xs:
            msg = "No lists yet. On the TI-84: STAT, 1:Edit, and type numbers into L1." if not self.busy else ""
            for i, line in enumerate(T.wrap(f.small, msg, box.w)):
                T.text(s, line, f.small, T.DIM, topleft=(box.x, box.y + i * 20))
            return
        rows = [("count", str(len(xs))), ("mean", fmt(round(st.fmean(xs), 6))),
                ("std. dev. (sample)", fmt(round(st.stdev(xs), 6)) if len(xs) > 1 else "–"),
                ("smallest", fmt(min(xs))), ("median", fmt(st.median(xs))), ("largest", fmt(max(xs))),
                ("sum", fmt(round(sum(xs), 6)))]
        for i, (k, v) in enumerate(rows):
            y = box.y + i * 26
            if y + 24 > box.bottom:
                break
            T.text(s, k, f.ui, T.DIM, topleft=(box.x, y))
            T.text(s, v, f.ui, T.FG, topright=(box.right, y))

    def draw_chart(self):
        s, f, b = self.screen, self.fonts, self.chart
        pygame.draw.rect(s, (28, 31, 38), b, border_radius=12)
        xs = self.lists.get(self.chosen) or []
        l1, l2 = self.lists.get("L1") or [], self.lists.get("L2") or []
        pair = len(l1) == len(l2) >= 2
        r = pygame.Rect(b.right - 220, b.y + 12, 200, 36)
        if pair:
            label = "Show L2 against L1" if self.mode == "values" else "Show the chosen list"
            T.button(s, f, r, label, T.PANEL, font=f.small)
            self.hits.append((r, lambda: setattr(self, "mode", "scatter" if self.mode == "values" else "values")))
        if self.mode == "scatter" and pair:
            self.scatter(pygame.Rect(b.x + 60, b.y + 70, b.w - 90, b.h - 120), l1, l2)
            return
        if not xs:
            T.text(s, "A chart of the chosen list appears here.", f.ui, T.DIM, center=b.center)
            return
        T.text(s, f"{self.chosen}: values in order", f.ui, T.FG, topleft=(b.x + 18, b.y + 18))
        top = pygame.Rect(b.x + 60, b.y + 60, b.w - 90, (b.h - 140) // 2)
        self.plot_points(top, list(range(1, len(xs) + 1)), xs, line=True)
        T.text(s, "histogram", f.ui, T.FG, topleft=(b.x + 18, top.bottom + 24))
        self.histogram(pygame.Rect(b.x + 60, top.bottom + 60, b.w - 90, (b.h - 140) // 2 - 30), xs)

    def axes(self, box, lo_x, hi_x, lo_y, hi_y):
        s, f = self.screen, self.fonts
        pygame.draw.rect(s, (40, 44, 54), box, 1)
        T.text(s, fmt(round(hi_y, 4)), f.tiny, T.DIM, topright=(box.x - 6, box.y))
        T.text(s, fmt(round(lo_y, 4)), f.tiny, T.DIM, bottomright=(box.x - 6, box.bottom))
        T.text(s, fmt(round(lo_x, 4)), f.tiny, T.DIM, topleft=(box.x, box.bottom + 4))
        T.text(s, fmt(round(hi_x, 4)), f.tiny, T.DIM, topright=(box.right, box.bottom + 4))

    def mapper(self, box, xs, ys):
        lo_x, hi_x, lo_y, hi_y = min(xs), max(xs), min(ys), max(ys)
        if hi_x == lo_x:
            hi_x, lo_x = hi_x + 1, lo_x - 1
        if hi_y == lo_y:
            hi_y, lo_y = hi_y + 1, lo_y - 1
        self.axes(box, lo_x, hi_x, lo_y, hi_y)
        return lambda x, y: (box.x + (x - lo_x) / (hi_x - lo_x) * box.w, box.bottom - (y - lo_y) / (hi_y - lo_y) * box.h)

    def plot_points(self, box, xs, ys, line=False):
        to = self.mapper(box, xs, ys)
        pts = [to(x, y) for x, y in zip(xs, ys)]
        if line and len(pts) > 1:
            pygame.draw.lines(self.screen, (70, 110, 150), False, pts, 2)
        for p in pts:
            pygame.draw.circle(self.screen, T.ACCENT, (int(p[0]), int(p[1])), 4 if len(pts) < 80 else 2)
        return to

    def histogram(self, box, xs):
        bins = max(4, min(20, int(math.sqrt(len(xs))) + 1))
        lo, hi = min(xs), max(xs)
        width = (hi - lo) / bins or 1
        counts = [0] * bins
        for x in xs:
            counts[min(bins - 1, int((x - lo) / width))] += 1
        top = max(counts)
        self.axes(box, lo, hi if hi > lo else lo + 1, 0, top)
        bw = box.w / bins
        for i, c in enumerate(counts):
            h = c / top * box.h
            pygame.draw.rect(self.screen, T.GOOD, (box.x + i * bw + 2, box.bottom - h, bw - 4, h))

    def scatter(self, box, xs, ys):
        s, f = self.screen, self.fonts
        T.text(s, "L2 against L1, with the line of best fit", f.ui, T.FG, topleft=(self.chart.x + 18, self.chart.y + 18))
        to = self.plot_points(box, xs, ys)
        mx, my = st.fmean(xs), st.fmean(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx == 0:
            return
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        icpt = my - slope * mx
        syy = sum((y - my) ** 2 for y in ys)
        r = slope * math.sqrt(sxx / syy) if syy else 1.0
        clip = s.get_clip()
        s.set_clip(box)
        pygame.draw.line(s, T.WARN, to(min(xs), icpt + slope * min(xs)), to(max(xs), icpt + slope * max(xs)), 2)
        s.set_clip(clip)
        sign = "−" if icpt < 0 else "+"
        T.text(s, f"y = {slope:.4g}x {sign} {abs(icpt):.4g}     r = {r:.4f}     r² = {r * r:.4f}", f.ui, T.WARN,
               topleft=(self.chart.x + 18, self.chart.bottom - 36))
