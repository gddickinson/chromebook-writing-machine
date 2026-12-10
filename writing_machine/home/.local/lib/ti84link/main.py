"""TI-84 Link: python3 main.py [--screenshot PREFIX]. Run by ~/.local/bin/ti84 inside cage.

Screens: Screen & keys (mirror_ui), Programs (programs_ui) with the Editor (editor_ui), Numbers & lists (vars_ui).
The USB link runs on its own thread (link.py). --screenshot renders every screen with a pretend calculator
(fake.py) to PREFIX-*.png, without a display or a TI-84.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")


class App:
    def __init__(self, screen, link):
        import pygame
        import theme as T
        from editor_ui import Editor
        from mirror_ui import MirrorScreen
        from programs_ui import ProgramsScreen
        from vars_ui import VarsScreen
        self.pg, self.T, self.Editor = pygame, T, Editor
        self.screen, self.link, self.fonts = screen, link, T.Fonts()
        self.screens = {"Screen & keys": MirrorScreen(self), "Programs": ProgramsScreen(self),
                        "Numbers & lists": VarsScreen(self)}
        self.bar = T.Bar(screen, self.fonts, "TI-84 Link", [])
        self.current, self.editor, self.running = None, None, True
        self.toast_text, self.toast_until, self.toast_good = "", 0.0, False
        self.show("Screen & keys")

    def tabs(self):
        return [(name, lambda n=name: self.show(n)) for name in self.screens] + [("Close", self.quit)]

    def show(self, name):
        self.editor = None
        self.current = name
        self.link.mirror = name == "Screen & keys"
        self.bar.title = "TI-84 Link"
        self.bar.set(self.tabs(), selected=name)
        page = self.screens[name]
        if hasattr(page, "entered"):
            page.entered()

    def open_editor(self, name, source, title="", about="", on_calc_only=False):
        self.editor = self.Editor(self, name, source, title, about, on_calc_only)
        self.link.mirror = False
        self.bar.title = f"Editing {name}"
        self.bar.set(self.editor.bar_buttons())

    def close_editor(self):
        self.show("Programs")

    def toast(self, text, good=False):
        self.toast_text, self.toast_until, self.toast_good = text, time.time() + 5, good

    def quit(self):
        self.running = False

    def page(self):
        return self.editor or self.screens[self.current]

    def handle(self, e):
        pg = self.pg
        w, h = self.screen.get_size()
        if e.type == pg.QUIT:
            self.running = False
        elif e.type in (pg.FINGERDOWN, pg.MOUSEBUTTONDOWN):
            if e.type == pg.MOUSEBUTTONDOWN and (e.button != 1 or getattr(e, "touch", False)):
                return
            x, y = (e.x * w, e.y * h) if e.type == pg.FINGERDOWN else e.pos
            if time.time() < self.toast_until and self.toast_rect().collidepoint(x, y):
                self.toast_until = 0
            elif not self.bar.tap(x, y):
                self.page().tap(x, y)
        elif e.type in (pg.FINGERMOTION, pg.MOUSEMOTION):
            if e.type == pg.MOUSEMOTION and (not e.buttons[0] or getattr(e, "touch", False)):
                return
            x, y = (e.x * w, e.y * h) if e.type == pg.FINGERMOTION else e.pos
            for name in ("motion", "drag"):
                fn = getattr(self.page(), name, None)
                if fn:
                    fn(x, y) if name == "motion" else fn(y)
        elif e.type in (pg.FINGERUP, pg.MOUSEBUTTONUP):
            fn = getattr(self.page(), "release", None)
            if fn:
                fn()
            if self.editor:
                self.editor.drag_y = None
        elif e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE and not self.editor:
            if self.current != "Screen & keys":
                self.show("Screen & keys")
            else:
                self.running = False
        elif e.type in (pg.KEYDOWN, pg.TEXTINPUT, pg.MOUSEWHEEL):
            self.page().key(e)

    def toast_rect(self):
        w, h = self.screen.get_size()
        return self.pg.Rect(w // 2 - 420, h - 92, 840, 72)

    def draw(self, now):
        T, s = self.T, self.screen
        s.fill(T.BG)
        state = self.link.state
        mood = {"ready": "happy", "unplugged": "sleepy", "busy": "surprised"}.get(state, "calm")
        self.bar.draw(now, mood)
        self.page().draw(now)
        if now < self.toast_until:
            r = self.toast_rect()
            self.pg.draw.rect(s, (40, 46, 58), r, border_radius=14)
            self.pg.draw.rect(s, T.GOOD if self.toast_good else T.WARN, r, 2, border_radius=14)
            lines = T.wrap(self.fonts.ui, self.toast_text, r.w - 40)[:2]
            for i, line in enumerate(lines):
                T.text(s, line, self.fonts.ui, T.FG, center=(r.centerx, r.centery + (i - (len(lines) - 1) / 2) * 26))

    def run(self):
        clock = self.pg.time.Clock()
        self.pg.key.start_text_input()
        while self.running:
            for e in self.pg.event.get():
                self.handle(e)
            self.link.poll()
            self.draw(time.time())
            self.pg.display.flip()
            clock.tick(30)
        self.link.stop()


def main(argv):
    shot = argv[argv.index("--screenshot") + 1] if "--screenshot" in argv else None
    if shot:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init()
    pygame.font.init()
    if shot:
        screen = pygame.display.set_mode((1366, 768))
    else:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("TI-84 Link")
    from link import Link
    if shot:
        import fake
        return fake.screenshots(App, screen, Link, shot)
    link = Link()
    link.start()
    App(screen, link).run()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
