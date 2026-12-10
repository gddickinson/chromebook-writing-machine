"""Table of values (like the TI-84's TABLE): x down the left, one column per visible y = f(x) line.

Start and Step are typed (tap them); Earlier / Later move by a page; dragging scrolls row by row.
TableView(app, rect): press / motion / release / key / text_input / draw.
"""
import math

import numpy as np
import pygame

from curves import eval_function
from expr import ExprError, compile_expr
from widgets import ACCENT, BG, DIM, FG, PANEL, TextField, button, fit_text, text

ROW = 38


class TableView:
    def __init__(self, app, rect):
        self.app, self.rect = app, pygame.Rect(rect)
        self.start, self.step = 0.0, 1.0
        self.fields = {"Start": TextField("0"), "Step": TextField("1")}
        self.focus, self.drag, self.error = None, None, ""
        top = self.rect.y + 12
        self.field_rects = {"Start": pygame.Rect(self.rect.x + 90, top, 150, 46),
                            "Step": pygame.Rect(self.rect.x + 320, top, 150, 46)}
        self.btns = [(pygame.Rect(self.rect.right - 280, top, 130, 46), "Earlier"),
                     (pygame.Rect(self.rect.right - 140, top, 130, 46), "Later")]
        self.body = pygame.Rect(self.rect.x + 12, top + 60, self.rect.w - 24, self.rect.bottom - top - 72)

    def rows(self):
        return max(1, (self.body.h - ROW) // ROW)

    def apply(self):
        try:
            self.start = compile_expr(self.fields["Start"].value).value(self.app.graph.env())
            step = compile_expr(self.fields["Step"].value).value(self.app.graph.env())
            if step == 0:
                raise ExprError("Step can't be 0")
            self.step, self.error = step, ""
        except ExprError as e:
            self.error = str(e)

    def shift(self, rows):
        self.start += rows * self.step
        self.fields["Start"].set(f"{self.start:.10g}")

    def press(self, x, y, finger=None):
        if not self.rect.collidepoint(x, y):
            return False
        for name, r in self.field_rects.items():
            if r.collidepoint(x, y):
                self.focus = name
                self.app.editing = True
                return True
        for r, label in self.btns:
            if r.collidepoint(x, y):
                self.shift(-self.rows() if label == "Earlier" else self.rows())
                return True
        self.focus = None
        self.drag = (y, self.start)
        return True

    def motion(self, x, y, finger=None):
        if self.drag:
            y0, s0 = self.drag
            rows = round((y0 - y) / ROW)
            self.start = s0 + rows * self.step
            self.fields["Start"].set(f"{self.start:.10g}")

    def release(self, x, y, finger=None):
        self.drag = None

    def key(self, k):
        if self.focus:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
                self.apply()
                self.focus = "Step" if self.focus == "Start" and k == pygame.K_TAB else None
                self.app.editing = self.focus is not None
            elif k == pygame.K_ESCAPE:
                self.focus, self.app.editing = None, False
            elif self.fields[self.focus].key(k):
                self.apply()
            return True
        if k in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            n = 1 if k in (pygame.K_UP, pygame.K_DOWN) else self.rows()
            self.shift(-n if k in (pygame.K_UP, pygame.K_PAGEUP) else n)
            return True
        return False

    def text_input(self, s):
        if self.focus:
            self.fields[self.focus].insert(s)
            self.apply()
            return True
        return False

    def draw(self, screen, now):
        f, graph = self.app.fonts, self.app.graph
        pygame.draw.rect(screen, BG, self.rect)
        for name, r in self.field_rects.items():
            text(screen, name, f.ui, DIM, midright=(r.x - 12, r.centery))
            pygame.draw.rect(screen, PANEL, r, border_radius=10)
            if self.focus == name:
                pygame.draw.rect(screen, ACCENT, r, 2, border_radius=10)
            self.fields[name].draw(screen, f.mono, r.inflate(-20, 0), FG, self.focus == name, now)
        for r, label in self.btns:
            button(screen, f, r, label, PANEL)
        if self.error:
            text(screen, self.error, f.small, (224, 108, 117), midleft=(self.field_rects["Step"].right + 16,
                                                                        self.field_rects["Step"].centery))
        funcs = [e for e in graph.visible() if e.parsed and e.parsed.kind == "function"]
        b = self.body
        pygame.draw.rect(screen, (26, 29, 36), b, border_radius=12)
        if not funcs:
            text(screen, "Type a y = … line on the left to see its values here.", f.ui, DIM,
                 center=b.center)
            return
        cols = 1 + len(funcs)
        cw = min(260, (b.w - 20) // cols)
        n = self.rows()
        xs = self.start + self.step * np.arange(n)
        env = graph.env()
        heads = ["x"] + [e.text for e in funcs]
        for c, h in enumerate(heads):
            x0 = b.x + 10 + c * cw
            colour = FG if c == 0 else funcs[c - 1].rgb
            text(screen, fit_text(f.mono_small, h, cw - 14), f.mono_small, colour, midleft=(x0 + 6, b.y + ROW // 2))
        pygame.draw.line(screen, (50, 56, 70), (b.x + 10, b.y + ROW), (b.x + 10 + cols * cw, b.y + ROW), 2)
        values = [eval_function(e, xs, env) for e in funcs]
        for r in range(n):
            y = b.y + ROW + r * ROW
            if r % 2:
                pygame.draw.rect(screen, (30, 34, 42), (b.x + 10, y, cols * cw, ROW))
            cells = [xs[r]] + [v[r] for v in values]
            for c, v in enumerate(cells):
                s = "undefined" if not math.isfinite(v) else f"{v:.8g}"
                text(screen, fit_text(f.mono, s, cw - 14), f.mono, FG if math.isfinite(v) else DIM,
                     midright=(b.x + 10 + (c + 1) * cw - 10, y + ROW // 2))
