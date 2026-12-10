"""The left panel: the graph's lines (tap to type, colour dot = show/hide, × = remove), sliders under the lines
that use parameters, "+ New line", and a strip of maths keys for touch typing.

Keys while a line is selected: type to edit; Enter = new line below; Up/Down = other lines; Esc = done.
EntryPanel(app, rect): tap / press / release / motion / key / text_input / draw / tick(dt) (slider animation).
Calls app.changed() whenever the graph changes.
"""
import pygame

from model import COLOURS
from widgets import ACCENT, BAD, BG, BTN, DIM, FG, PANEL, Slider, TextField, button, fit_text, text

ROW_H, ERR_H, SLIDER_H, NEW_H = 58, 24, 56, 50
KEYS = [[("x", "x"), ("y", "y"), ("θ", "θ"), ("t", "t"), ("π", "π"), ("^", "^"), ("x²", "^2"), ("√", "sqrt(")],
        [("( )", "()"), (")", ")"), ("=", " = "), ("<", " < "), ("≥", " ≥ "), (",", ", "), ("|x|", "||"),
         ("{ }", " {}")]]


class EntryPanel:
    def __init__(self, app, rect):
        self.app, self.rect = app, pygame.Rect(rect)
        self.selected, self.field, self.scroll = None, TextField(), 0
        self.sliders, self.hits, self.drag = {}, [], None
        kh = 50
        self.keys_rect = pygame.Rect(self.rect.x, self.rect.bottom - 2 * kh - 22, self.rect.w, 2 * kh + 22)
        self.list_rect = pygame.Rect(self.rect.x, self.rect.y, self.rect.w, self.keys_rect.y - self.rect.y)
        self.key_hits = []
        kw = (self.rect.w - 16 - 7 * 6) / 8
        for r, row in enumerate(KEYS):
            for c, (label, ins) in enumerate(row):
                rr = pygame.Rect(int(self.rect.x + 8 + c * (kw + 6)), self.keys_rect.y + 10 + r * (kh + 6), int(kw), kh)
                self.key_hits.append((rr, label, ins))

    @property
    def graph(self):
        return self.app.graph

    # --- selection and editing ---------------------------------------------------------------
    def select(self, entry):
        self.selected = entry
        if entry is not None:
            self.field.set(entry.text)
            self.app.editing = True
        else:
            self.app.editing = False

    def commit(self):
        e = self.selected
        if e is None or e.data is not None:
            return
        if e.text != self.field.value:
            e.text = self.field.value
            e.parse()
            self.graph.sync_sliders()
            self.app.changed()

    def new_line(self, after=None):
        idx = self.graph.entries.index(after) + 1 if after in self.graph.entries else None
        e = self.graph.add("", at=idx)
        self.select(e)
        self.app.changed()

    def move(self, d):
        es = self.graph.entries
        if self.selected in es:
            i = min(len(es) - 1, max(0, es.index(self.selected) + d))
            self.select(es[i])

    def insert(self, s):
        if self.selected is None or self.selected.data is not None:
            self.new_line()
        self.field.insert(s)
        self.commit()

    def key(self, k):
        if self.selected is None:
            return False
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.new_line(self.selected)
        elif k == pygame.K_UP:
            self.move(-1)
        elif k == pygame.K_DOWN:
            self.move(1)
        elif k == pygame.K_ESCAPE:
            self.select(None)
        elif self.selected.data is None and self.field.key(k):
            self.commit()
        elif k in (pygame.K_BACKSPACE, pygame.K_DELETE) and self.selected.data is not None:
            self.remove(self.selected)
        else:
            return False
        return True

    def text_input(self, s):
        if self.selected is not None and self.selected.data is None:
            self.field.insert(s)
            self.commit()
            return True
        return False

    def remove(self, entry):
        if entry is self.selected:
            self.select(None)
        self.graph.remove(entry)
        self.app.changed()

    # --- pointer ------------------------------------------------------------------------------
    def press(self, x, y):
        """Pointer down in the panel. Returns True if it was ours."""
        if not self.rect.collidepoint(x, y):
            return False
        for rect, kind, payload in self.hits:
            if rect.collidepoint(x, y) and kind == "slider":
                if Slider.play_rect(rect).collidepoint(x, y):
                    sl = self.sliders.setdefault(payload, Slider(payload))
                    sl.playing = not sl.playing
                    return True
                self.drag = ("slider", payload, rect)
                self.motion(x, y)
                return True
        self.drag = ("scroll", y, self.scroll, x, y)
        return True

    def motion(self, x, y):
        if not self.drag:
            return
        if self.drag[0] == "slider":
            _, name, rect = self.drag
            s = self.graph.sliders.get(name)
            if s:
                sl = self.sliders.setdefault(name, Slider(name))
                sl.playing = False
                self.graph.set_slider(name, sl.value_at(s, rect, x))
                self.app.changed(slider=True)
        else:
            _, y0, s0, _, _ = self.drag
            self.scroll = max(0, min(self.max_scroll(), s0 - (y - y0)))

    def release(self, x, y):
        d, self.drag = self.drag, None
        if d and d[0] == "scroll" and abs(y - d[4]) < 10 and abs(x - d[3]) < 10:
            self.tap(x, y)

    def tap(self, x, y):
        for rect, label, ins in self.key_hits:
            if rect.collidepoint(x, y):
                self.insert(ins)
                return
        for rect, kind, payload in self.hits:
            if not rect.collidepoint(x, y):
                continue
            if kind == "dot":
                payload.on = not payload.on
                self.app.changed()
            elif kind == "remove":
                self.remove(payload)
            elif kind == "text":
                if self.selected is not payload:
                    self.select(payload)
                if payload.data is None:
                    self.field.click(self.app.fonts.mono, x - rect.x - 4)
            elif kind == "new":
                self.new_line(self.graph.entries[-1])
            return
        self.select(None)

    def wheel(self, dy):
        self.scroll = max(0, min(self.max_scroll(), self.scroll - dy * 40))

    def max_scroll(self):
        return max(0, getattr(self, "content_h", 0) - self.list_rect.h)

    def tick(self, dt):
        moved = False
        for name, sl in self.sliders.items():
            s = self.graph.sliders.get(name)
            v = sl.tick(s, dt) if s else None
            if v is not None:
                self.graph.set_slider(name, v)
                moved = True
        if moved:
            self.app.changed(slider=True)

    # --- drawing -----------------------------------------------------------------------------
    def draw(self, screen, now):
        f = self.app.fonts
        pygame.draw.rect(screen, (26, 29, 36), self.rect)
        clip = screen.get_clip()
        screen.set_clip(self.list_rect)
        self.hits, y = [], self.list_rect.y + 8 - self.scroll
        w = self.rect.w
        for e in self.graph.entries:
            focused = e is self.selected
            row = pygame.Rect(self.rect.x + 8, y, w - 16, ROW_H)
            pygame.draw.rect(screen, (40, 46, 60) if focused else PANEL, row, border_radius=12)
            if focused:
                pygame.draw.rect(screen, ACCENT, row, 2, border_radius=12)
            dot = pygame.Rect(row.x, row.y, 48, ROW_H)
            c = COLOURS[e.colour]
            if e.on:
                pygame.draw.circle(screen, c, dot.center, 12)
            else:
                pygame.draw.circle(screen, c, dot.center, 12, 3)
            if e.data is not None:
                pygame.draw.circle(screen, BG, dot.center, 4)
            tr = pygame.Rect(row.x + 50, row.y, row.w - 96, ROW_H)
            if e.data is not None:
                text(screen, fit_text(f.ui, e.label(), tr.w), f.ui, FG, midleft=(tr.x + 4, tr.centery))
            elif focused:
                self.field.draw(screen, f.mono, tr.inflate(-8, 0), FG, True, now, "type a formula: y = x^2")
            else:
                shown = e.text or "tap to type a formula"
                text(screen, fit_text(f.mono, shown, tr.w - 8), f.mono, FG if e.text else DIM,
                     midleft=(tr.x + 4, tr.centery))
            xr = pygame.Rect(row.right - 44, row.y + 9, 38, ROW_H - 18)
            button(screen, f, xr, "×", BTN, DIM)
            self.hits += [(dot, "dot", e), (tr, "text", e), (xr, "remove", e)]
            y += ROW_H + 4
            if e.error and e.text.strip():
                text(screen, fit_text(f.small, e.error, w - 70), f.small, BAD, topleft=(row.x + 54, y - 2))
                y += ERR_H
            for name in self.graph.params_of(e):
                s = self.graph.sliders.get(name)
                if not s:
                    continue
                sr = pygame.Rect(row.x + 20, y, row.w - 20, SLIDER_H)
                self.sliders.setdefault(name, Slider(name)).draw(screen, f, sr, s, c)
                self.hits.append((sr, "slider", name))
                y += SLIDER_H
            y += 4
        nr = pygame.Rect(self.rect.x + 8, y, w - 16, NEW_H)
        button(screen, f, nr, "+  New line", (34, 38, 48), DIM)
        self.hits.append((nr, "new", None))
        self.content_h = y + NEW_H + 16 + self.scroll - self.list_rect.y
        screen.set_clip(clip)
        if self.max_scroll():
            frac = self.list_rect.h / (self.content_h or 1)
            bar_h = max(30, self.list_rect.h * frac)
            by = self.list_rect.y + (self.list_rect.h - bar_h) * self.scroll / self.max_scroll()
            pygame.draw.rect(screen, BTN, (self.rect.right - 6, by, 4, bar_h), border_radius=2)
        pygame.draw.rect(screen, (30, 34, 42), self.keys_rect)
        for rect, label, _ in self.key_hits:
            button(screen, f, rect, label, (44, 62, 84), FG, font=f.ui)
        pygame.draw.line(screen, (40, 44, 54), (self.rect.right - 1, self.rect.y), (self.rect.right - 1, self.rect.bottom))
