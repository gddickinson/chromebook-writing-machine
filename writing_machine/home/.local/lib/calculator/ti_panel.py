"""TI-84 panel for the calculator (the "TI-84" button): send the answer to the TI-84, or bring its numbers here.

Uses the TI-84 Link driver (~/.local/lib/ti84link/ti84). Each action connects, does its job and disconnects, on a
background thread (connecting takes about 2 seconds), so the calculator never freezes. Without the calculator or
the USB library it just says so.
"""
import os
import sys
import threading

import pygame

LINK_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ti84link")
LETTERS = [chr(65 + i) for i in range(26)] + ["θ"]
BG, PANEL, FG, DIM, ACCENT, WARN = (24, 27, 34), (44, 49, 62), (220, 224, 232), (120, 126, 140), (97, 175, 239), (229, 192, 123)


def _calc():
    if LINK_DIR not in sys.path:
        sys.path.insert(0, LINK_DIR)
    from ti84 import Calc
    return Calc()


class TIPanel:
    def __init__(self, owner):
        self.owner = owner                     # the Calculator: .ans, .use_value(text), .screen
        self.open, self.busy, self.message = False, False, ""
        self.numbers = None                    # {letter: value} read from the TI-84
        self.hits = []

    def toggle(self):
        self.open = not self.open
        if self.open and self.numbers is None:
            self.fetch()

    # --- link jobs (background thread) ---------------------------------------------------------------
    def _run(self, job, busy_text):
        if self.busy:
            return
        self.busy, self.message = True, busy_text

        def work():
            try:
                from ti84.values import REAL, show_name
                c = _calc()
                try:
                    self.message = job(c, REAL, show_name)
                finally:
                    c.t.close()
            except ImportError:
                self.message = "The TI-84 link isn't installed (python3-usb)."
            except Exception as err:          # USB errors of all kinds: explain, never crash the calculator
                text = str(err)
                self.message = ("The TI-84 isn't plugged in or is switched off." if "not found" in text
                                else "The TI-84 didn't answer. Is it on the home screen?")
            self.busy = False
        threading.Thread(target=work, daemon=True).start()

    def fetch(self):
        def job(c, REAL, show_name):
            found = {}
            for v in c.list_vars():
                name = show_name(v["name"])
                if v["type"] == REAL and name in LETTERS:
                    found[name] = c.get_real("THETA" if name == "θ" else name)
            self.numbers = found
            return f"{len(found)} numbers on the TI-84. Tap one to use it." if found else "No numbers stored on the TI-84."
        self._run(job, "Reading the TI-84…")

    def send(self, letter):
        value = self.owner.ans

        def job(c, REAL, show_name):
            c.set_real("THETA" if letter == "θ" else letter, value)
            if self.numbers is not None:
                self.numbers[letter] = value
            return f"Stored {value:.10g} in {letter} on the TI-84."
        self._run(job, f"Sending to {letter}…")

    # --- events and drawing ---------------------------------------------------------------------------
    def tap(self, x, y):
        for rect, fn in self.hits:
            if rect.collidepoint(x, y):
                fn()
                return True
        return self.rect.collidepoint(x, y)

    def draw(self, screen, fonts, rect):
        """fonts: (small, normal). Draws over the tape area."""
        small, normal = fonts
        self.rect, self.hits = rect, []
        pygame.draw.rect(screen, BG, rect, border_radius=16)
        pygame.draw.rect(screen, ACCENT, rect, 2, border_radius=16)
        x, y = rect.x + 16, rect.y + 12

        def label(s, colour=DIM, font=small):
            nonlocal y
            img = font.render(s, True, colour)
            screen.blit(img, (x, y))
            y += img.get_height() + 6

        from engine import fmt
        label("TI-84", FG, normal)
        label(f"Send the answer ({fmt(self.owner.ans)}) to a letter:")
        cw, ch = (rect.w - 32) // 7, 38
        for i, name in enumerate(LETTERS):
            r = pygame.Rect(x + (i % 7) * cw, y + (i // 7) * (ch + 4), cw - 4, ch)
            pygame.draw.rect(screen, PANEL, r, border_radius=8)
            img = normal.render(name, True, FG)
            screen.blit(img, img.get_rect(center=r.center))
            self.hits.append((r, lambda n=name: self.send(n)))
        y += 4 * (ch + 4) + 10
        label("Numbers on the TI-84 (tap to use one):")
        if self.numbers:
            col_w = (rect.w - 32) // 2
            for i, (name, v) in enumerate(sorted(self.numbers.items())):
                r = pygame.Rect(x + (i % 2) * col_w, y + (i // 2) * 34, col_w - 6, 30)
                if r.bottom > rect.bottom - 80:
                    break
                pygame.draw.rect(screen, PANEL, r, border_radius=8)
                img = small.render(f"{name} = {fmt(v)}", True, FG)
                screen.blit(img, img.get_rect(midleft=(r.x + 10, r.centery)))
                self.hits.append((r, lambda v=v: self.owner.use_value(v)))
        refresh = pygame.Rect(x, rect.bottom - 70, 140, 34)
        pygame.draw.rect(screen, PANEL, refresh, border_radius=8)
        img = small.render("Read again", True, FG)
        screen.blit(img, img.get_rect(center=refresh.center))
        self.hits.append((refresh, self.fetch))
        close = pygame.Rect(rect.right - 116, rect.bottom - 70, 100, 34)
        pygame.draw.rect(screen, PANEL, close, border_radius=8)
        img = small.render("Done", True, FG)
        screen.blit(img, img.get_rect(center=close.center))
        self.hits.append((close, self.toggle))
        if self.message:
            img = small.render(self.message if len(self.message) < 60 else self.message[:57] + "…", True,
                               WARN if self.busy else DIM)
            screen.blit(img, (x, rect.bottom - 30))
