"""Ghost Graph: the window, the top bar and which screen is showing.

Screens: Graph (lines on the left, the graph on the right), Table (lines on the left, values on the right),
Data (files, the TI-84's lists and samples, with fits), Examples (gallery, saved graphs, saving).
"To TI-84" sends the y = … lines as Y1, Y2... (ti_send.py). Esc: stop typing, then back to Graph, then close.
The graph in use is kept in ~/.local/share/ghost_graph/last.json, so the app reopens where you left off.
"""
import time

import pygame

import store
from data_view import DataView
from entry_panel import EntryPanel
from gallery_view import GalleryView
from model import Graph
from plot_area import PlotArea
from table_view import TableView
from ti_send import TISender
from widgets import BAD, BAR_H, BG, GOOD, Bar, Fonts, Toast

PANEL_W = 440
STARTER = ["y = sin x", "y = x^2/4 - 2"]


class App:
    def __init__(self, screen, graph=None):
        self.screen = screen
        self.w, self.h = screen.get_size()
        self.fonts = Fonts()
        self.graph = graph or store.load_state() or self.starter()
        self.version, self.structure, self.dirty_at, self.editing = 0, 0, None, False
        self.running, self.tab = True, "Graph"
        self.toaster, self.sender = Toast(), TISender()
        body = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H)
        right = pygame.Rect(PANEL_W, BAR_H, self.w - PANEL_W, self.h - BAR_H)
        self.panel = EntryPanel(self, (0, BAR_H, PANEL_W, self.h - BAR_H))
        self.plot = PlotArea(self, right)
        self.table = TableView(self, right)
        self.data = DataView(self, body)
        self.gallery = GalleryView(self, body)
        self.bar_spec = [("Graph", lambda: self.show("Graph")), ("Table", lambda: self.show("Table")),
                         ("Data", lambda: self.show("Data")), ("Examples", lambda: self.show("Examples")),
                         ("To TI-84", self.send_ti), ("Close", self.quit)]
        self.bar = Bar(screen, self.fonts, "Ghost Graph", self.bar_spec)
        self.show("Graph")

    @staticmethod
    def starter():
        g = Graph(title="First graph")
        g.entries.clear()
        for t in STARTER:
            g.add(t)
        return g

    # --- state ---------------------------------------------------------------------------------
    def set_graph(self, g):
        self.panel.select(None)
        self.panel.sliders.clear()
        self.graph = g
        self.plot.reset_view(g.window)
        self.changed()

    def changed(self, slider=False):
        """The graph changed. A slider move counts as movement: the marked points wait until it settles."""
        self.version += 1
        if not slider:
            self.structure += 1
        self.plot.changed()
        if self.dirty_at is None:
            self.dirty_at = time.time()

    def show(self, tab):
        self.tab = tab
        self.bar.set(self.bar_spec, selected=tab)
        if tab == "Data":
            self.data.refresh()

    def toast(self, msg, bad=False):
        self.toaster.show(msg, time.time(), 5 if bad else 4, BAD if bad else GOOD)

    def send_ti(self):
        self.sender.send(self.graph)
        if self.sender.state == "busy":
            self.toast(self.sender.message)
        elif self.sender.message:
            self.toast(self.sender.message, bad=True)
            self.sender.state = "idle"

    def picture(self):
        """The graph area as a Surface, drawn for a document (no buttons; a legend)."""
        surf = self.screen.copy()
        self.plot.draw(surf, time.time(), chrome=False)
        return surf.subsurface(self.plot.rect).copy()

    def quit(self):
        self.running = False

    # --- events --------------------------------------------------------------------------------
    def views(self):
        return {"Graph": [self.panel, self.plot], "Table": [self.panel, self.table],
                "Data": [self.data], "Examples": [self.gallery]}[self.tab]

    def press(self, x, y, finger=None):
        if y < BAR_H:
            self.bar.tap(x, y)
            return
        self.pressed = None
        for v in self.views():
            if v is self.panel:
                if v.press(x, y):
                    self.pressed = v
                    return
            elif v.press(x, y, finger):
                self.pressed = v
                return

    def motion(self, x, y, finger=None):
        v = getattr(self, "pressed", None)
        if v is self.panel:
            v.motion(x, y)
        elif v is not None:
            v.motion(x, y, finger)

    def release(self, x, y, finger=None):
        v = getattr(self, "pressed", None)
        if v is self.panel:
            v.release(x, y)
        elif v is not None:
            v.release(x, y, finger)
        if finger is None or not getattr(self.plot, "fingers", None):
            self.pressed = None

    def key(self, k):
        if self.tab in ("Graph", "Table") and self.panel.selected is not None:
            self.panel.key(k)                             # while typing a line, keys belong to it
            return
        view = {"Graph": self.plot, "Table": self.table, "Data": self.data, "Examples": self.gallery}[self.tab]
        if view.key(k):
            return
        if k == pygame.K_ESCAPE:
            if self.tab != "Graph":
                self.show("Graph")
            else:
                self.running = False
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.tab in ("Graph", "Table"):
            self.panel.new_line(self.graph.entries[-1])

    def text_input(self, s):
        if self.tab in ("Graph", "Table") and self.panel.text_input(s):
            return
        if self.tab == "Table" and self.table.text_input(s):
            return
        if self.tab == "Examples" and self.gallery.text_input(s):
            return
        if self.tab == "Graph" and s in ("+", "-", "−"):
            self.plot.zoom_key("+" if s == "+" else "-")  # not typing a line: + and − zoom
        elif self.tab in ("Graph", "Table") and s.strip() and s != "=":
            self.panel.insert(s)                          # typing starts a new line

    def handle(self, e):
        W, H = self.w, self.h
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.FINGERDOWN:
            self.press(e.x * W, e.y * H, e.finger_id)
        elif e.type == pygame.FINGERMOTION:
            self.motion(e.x * W, e.y * H, e.finger_id)
        elif e.type == pygame.FINGERUP:
            self.release(e.x * W, e.y * H, e.finger_id)
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and getattr(e, "touch", False):
            return                                        # SDL's copy of a touch: already handled
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.press(*e.pos)
        elif e.type == pygame.MOUSEMOTION and e.buttons[0]:
            self.motion(*e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.release(*e.pos)
        elif e.type == pygame.MOUSEWHEEL:
            x, y = pygame.mouse.get_pos()
            if self.tab == "Graph" and self.plot.rect.collidepoint(x, y):
                self.plot.wheel(e.y, x, y)
            elif self.tab in ("Graph", "Table") and self.panel.rect.collidepoint(x, y):
                self.panel.wheel(e.y)
            elif self.tab == "Data":
                self.data.wheel(e.y)
            elif self.tab == "Examples":
                self.gallery.wheel(e.y)
        elif e.type == pygame.KEYDOWN:
            self.key(e.key)
        elif e.type == pygame.TEXTINPUT:
            self.text_input(e.text)

    # --- loop ----------------------------------------------------------------------------------
    def tick(self, dt, now):
        self.panel.tick(dt)
        self.data.poll()
        if self.sender.state in ("done", "error"):
            self.toast(self.sender.message, bad=self.sender.state == "error")
            self.sender.state = "idle"
        if self.dirty_at and now - self.dirty_at > 3:
            store.save_state(self.graph)
            self.dirty_at = None

    def animating(self):
        return any(sl.playing for sl in self.panel.sliders.values())

    def draw(self, now):
        s = self.screen
        s.fill(BG)
        for v in self.views():
            v.draw(s, now)
        self.bar.draw(now, "happy" if self.sender.state != "busy" else "surprised")
        self.toaster.draw(s, self.fonts, now)
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        pygame.key.start_text_input()
        last = drawn = time.time()
        while self.running:
            events = pygame.event.get()
            for e in events:
                self.handle(e)
            now = time.time()
            self.tick(now - last, now)
            last = now
            busy = (events or self.animating() or now < self.toaster.until + 0.1 or self.sender.state == "busy"
                    or self.data.ti.state == "busy")
            if busy or now - drawn > 0.5:                 # idle: redraw twice a second (cursor, ghost)
                self.draw(now)
                drawn = now
            clock.tick(30)
        store.save_state(self.graph)
        return 0

