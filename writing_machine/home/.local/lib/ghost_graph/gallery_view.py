"""Examples gallery and your saved graphs, as cards with a small picture. Tap one to open it.

Also the Save panel (top right): type a name, then Save graph (~/writing/graphs/NAME.json), Save picture
(NAME.png of the graph area) or New graph (an empty one; the current graph stays saved as "last").
GalleryView(app, rect): press / motion / release / key / text_input / draw / wheel.
"""
import time

import pygame

import store
from curves import draw_entry
from examples import GALLERY
from model import Graph
from view import View, draw_grid
from widgets import ACCENT, BG, DIM, FG, PANEL, TextField, button, fit_text, text

CARD_W, CARD_H, PIC_H = 300, 236, 168


def graph_from_example(ex):
    g = Graph(title=ex["title"], window=list(ex["window"]))
    g.entries.clear()
    for t in ex["entries"]:
        g.add(t)
    g.sync_sliders()
    g.square = ex.get("square", False)
    return g


class GalleryView:
    def __init__(self, app, rect):
        self.app, self.rect = app, pygame.Rect(rect)
        self.section, self.scroll, self.hits, self.pics = "Examples", 0, [], {}
        self.name, self.focus, self.saved = TextField(), False, []
        self.drag, self.max_scroll = None, 0

    def items(self):
        if self.section == "Examples":
            return [(ex["title"], ex["about"], ("example", ex)) for ex in GALLERY]
        self.saved = store.list_graphs()
        return [(n, "saved " + time.strftime("%d %b %H:%M", time.localtime(m)), ("file", p))
                for n, p, m in self.saved]

    def picture(self, key, make_graph):
        if key not in self.pics:
            surf = pygame.Surface((CARD_W - 16, PIC_H))
            try:
                g = make_graph()
                v = View(surf.get_rect(), *g.window)
                if getattr(g, "square", False):
                    v.square()
                draw_grid(surf, v, self.app.fonts.tiny)
                env = g.env()
                for e in g.visible():
                    draw_entry(surf, v, e, env)
            except Exception:                     # noqa: BLE001 (a broken saved file must not stop the gallery)
                surf.fill((40, 30, 34))
            self.pics[key] = surf
        return self.pics[key]

    def open(self, kind, payload):
        if kind == "example":
            g = graph_from_example(payload)
            square = g.square
        else:
            try:
                g, square = store.load_graph(payload), False
            except (OSError, ValueError, KeyError) as e:
                self.app.toast(f"Couldn't open it: {e}", bad=True)
                return
        self.app.set_graph(g)
        if square:
            self.app.plot.view.square()
            self.app.plot.changed()
        self.app.show("Graph")

    # --- input -------------------------------------------------------------------------------
    def press(self, x, y, finger=None):
        if not self.rect.collidepoint(x, y):
            return False
        self.drag = (y, self.scroll, x)
        return True

    def motion(self, x, y, finger=None):
        if self.drag:
            y0, s0, _ = self.drag
            self.scroll = max(0, min(self.max_scroll, s0 - (y - y0)))

    def release(self, x, y, finger=None):
        d, self.drag = self.drag, None
        if d and abs(y - d[0]) < 10 and abs(x - d[2]) < 10:
            self.tap(x, y)

    def wheel(self, dy):
        self.scroll = max(0, min(self.max_scroll, self.scroll - dy * 60))

    def tap(self, x, y):
        self.focus = False
        self.app.editing = False
        for r, kind, payload in self.hits:
            if r.collidepoint(x, y):
                if kind == "section":
                    self.section, self.scroll = payload, 0
                elif kind == "name":
                    self.focus = self.app.editing = True
                elif kind == "save":
                    self.save(payload)
                elif kind in ("example", "file"):
                    self.open(kind, payload)
                return

    def save(self, what):
        name = self.name.value or self.app.graph.title
        if what == "graph":
            path = store.save_graph(self.app.graph, name)
            self.pics.pop(path, None)
            self.app.toast(f"Saved as ~/writing/graphs/{path.rsplit('/', 1)[1]}")
        elif what == "picture":
            path = store.save_picture(self.app.picture(), name)
            self.app.toast(f"Picture saved: ~/writing/graphs/{path.rsplit('/', 1)[1]}")
        elif what == "new":
            self.app.set_graph(Graph())
            self.app.show("Graph")

    def key(self, k):
        if self.focus:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.save("graph")
            elif k == pygame.K_ESCAPE:
                self.focus = self.app.editing = False
            else:
                self.name.key(k)
            return True
        return False

    def text_input(self, s):
        if self.focus:
            self.name.insert(s)
            return True
        return False

    # --- drawing ------------------------------------------------------------------------------
    def draw(self, screen, now):
        f, r = self.app.fonts, self.rect
        pygame.draw.rect(screen, BG, r)
        self.hits = []
        x = r.x + 16
        for s in ("Examples", "My graphs"):
            b = pygame.Rect(x, r.y + 12, 150, 44)
            button(screen, f, b, s, ACCENT if s == self.section else PANEL, BG if s == self.section else FG)
            self.hits.append((b, "section", s))
            x += 160
        nr = pygame.Rect(r.right - 760, r.y + 12, 280, 44)
        pygame.draw.rect(screen, PANEL, nr, border_radius=10)
        if self.focus:
            pygame.draw.rect(screen, ACCENT, nr, 2, border_radius=10)
        self.name.draw(screen, f.ui, nr.inflate(-20, 0), FG, self.focus, now, "name: " + self.app.graph.title)
        self.hits.append((nr, "name", None))
        x = nr.right + 10
        for label, what in (("Save graph", "graph"), ("Save picture", "picture"), ("New graph", "new")):
            w = f.ui.size(label)[0] + 30
            b = pygame.Rect(x, r.y + 12, w, 44)
            button(screen, f, b, label, PANEL)
            self.hits.append((b, "save", what))
            x += w + 8
        area = pygame.Rect(r.x, r.y + 68, r.w, r.h - 68)
        clip = screen.get_clip()
        screen.set_clip(area)
        items = self.items()
        cols = max(1, (r.w - 16) // (CARD_W + 16))
        for i, (title, about, (kind, payload)) in enumerate(items):
            cx = r.x + 16 + (i % cols) * (CARD_W + 16)
            cy = area.y + (i // cols) * (CARD_H + 16) - self.scroll
            card = pygame.Rect(cx, cy, CARD_W, CARD_H)
            if card.bottom < area.y or card.y > area.bottom:
                continue
            pygame.draw.rect(screen, (30, 34, 44), card, border_radius=14)
            maker = (lambda p=payload: graph_from_example(p)) if kind == "example" else \
                (lambda p=payload: store.load_graph(p))
            key = payload["title"] if kind == "example" else payload
            screen.blit(self.picture(key, maker), (cx + 8, cy + 8))
            text(screen, fit_text(f.ui, title, CARD_W - 20), f.ui, FG, topleft=(cx + 12, cy + PIC_H + 14))
            text(screen, fit_text(f.tiny, about, CARD_W - 20), f.tiny, DIM, topleft=(cx + 12, cy + PIC_H + 40))
            self.hits.append((card, kind, payload))
        if not items:
            text(screen, "No saved graphs yet: use Save graph above.", f.ui, DIM, center=area.center)
        rows = (len(items) + cols - 1) // cols
        self.max_scroll = max(0, rows * (CARD_H + 16) - area.h + 16)
        screen.set_clip(clip)
