"""Screen & keys: the TI-84's screen, big and live, beside a touch copy of its keypad.

Tap 2nd or ALPHA, then a key, for the gold or green function on the real calculator. The Chromebook keyboard types
too: digits, letters, + - * / ^ ( ) , . " : {} [] (~ is the negative sign, > is STO), Enter, Backspace = DEL,
Delete = CLEAR, arrows. Save picture keeps the screen as a PNG in ~/writing/ti84/screens (backed up).
"""
import os
import time

import pygame

import theme as T
from keypad import ROWS, TYPED

SCALE = 7
SHOTS = os.path.expanduser("~/writing/ti84/screens")
STATE_TEXT = {"unplugged": "Plug the TI-84 into a USB port and switch it on.",
              "connecting": "Connecting to the TI-84…",
              "busy": "The TI-84 isn't answering: a program may be running, or it is off. Still trying…",
              "ready": ""}
SPECIAL = {pygame.K_RETURN: "ENTER", pygame.K_KP_ENTER: "ENTER", pygame.K_BACKSPACE: "DEL",
           pygame.K_DELETE: "CLEAR", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT", pygame.K_UP: "UP",
           pygame.K_DOWN: "DOWN"}


class MirrorScreen:
    def __init__(self, app):
        self.app, self.screen, self.fonts, self.link = app, app.screen, app.fonts, app.link
        self.w, self.h = self.screen.get_size()
        self.shift = None                                  # "2nd" or "alpha" while waiting for the next key
        self.flash = None
        self.lcd = pygame.Rect(24, T.BAR_H + 22, 96 * SCALE, 64 * SCALE)
        y = self.lcd.bottom + 20
        self.buttons = [(pygame.Rect(24, y, 190, 50), "Save picture", self.save_picture),
                        (pygame.Rect(226, y, 150, 50), "Home", lambda: self.press("QUIT")),
                        (pygame.Rect(388, y, 150, 50), "Clear", lambda: self.press("CLEAR"))]
        self.layout_keys()

    def layout_keys(self):
        left, top = self.lcd.right + 30, T.BAR_H + 12
        cols, rows = 5, len(ROWS)
        kw = (self.w - left - 16 - (cols - 1) * 8) / cols
        kh = (self.h - top - 12 - (rows - 1) * 6) / rows
        self.keys = []
        for r, row in enumerate(ROWS):
            for c, key in enumerate(row):
                rect = pygame.Rect(int(left + c * (kw + 8)), int(top + r * (kh + 6)), int(kw), int(kh))
                self.keys.append((rect, key))

    # --- actions --------------------------------------------------------------------------------------
    def press(self, name):
        if self.link.state != "ready":
            self.app.toast(STATE_TEXT.get(self.link.state) or "The TI-84 isn't ready.")
            return
        self.link.keys(name, done=self.after_key)

    def after_key(self, _, error):
        if error:
            self.app.toast(error)

    def tap_key(self, rect, key):
        label, name, l2, n2, la, na = key
        self.flash = (rect, time.time())
        if name == "<2nd>":
            self.shift = None if self.shift == "2nd" else "2nd"
            return
        if name == "<alpha>":
            self.shift = None if self.shift == "alpha" else "alpha"
            return
        chosen = {"2nd": n2, "alpha": na}.get(self.shift, name)
        what = {"2nd": l2, "alpha": la}.get(self.shift, label)
        self.shift = None
        if chosen is None:
            self.app.toast(f"{what or label}: the link can't press that one; use the calculator itself.")
            return
        self.press(chosen)

    def save_picture(self):
        if self.link.screen is None:
            self.app.toast("No picture from the TI-84 yet.")
            return
        os.makedirs(SHOTS, exist_ok=True)
        path = os.path.join(SHOTS, time.strftime("ti84-%Y-%m-%d-%H%M%S.png"))
        pygame.image.save(T.lcd_surface(self.link.screen, 4), path)
        self.app.toast("Saved in writing/ti84/screens.", good=True)

    # --- events ---------------------------------------------------------------------------------------
    def tap(self, x, y):
        for rect, label, fn in self.buttons:
            if rect.collidepoint(x, y):
                fn()
                return
        for rect, key in self.keys:
            if rect.collidepoint(x, y):
                self.tap_key(rect, key)
                return

    def key(self, e):
        if e.type == pygame.KEYDOWN and e.key in SPECIAL:
            self.press(SPECIAL[e.key])
        elif e.type == pygame.TEXTINPUT and e.text in TYPED:
            self.press(TYPED[e.text])

    # --- drawing --------------------------------------------------------------------------------------
    def draw(self, now):
        s, f = self.screen, self.fonts
        frame = self.lcd.inflate(28, 28)
        pygame.draw.rect(s, (14, 16, 20), frame, border_radius=18)
        if self.link.screen is not None:
            s.blit(T.lcd_surface(self.link.screen, SCALE), self.lcd)
            if self.link.state != "ready":
                veil = pygame.Surface(self.lcd.size, pygame.SRCALPHA)
                veil.fill((20, 22, 28, 150))
                s.blit(veil, self.lcd)
        else:
            pygame.draw.rect(s, (40, 44, 40), self.lcd)
        msg = STATE_TEXT.get(self.link.state, "")
        if msg:
            for i, line in enumerate(T.wrap(f.ui, msg, self.lcd.w - 60)):
                T.text(s, line, f.ui, T.WARN, center=(self.lcd.centerx, self.lcd.centery - 14 + i * 28))
        for rect, label, _ in self.buttons:
            T.button(s, f, rect, label, T.PANEL)
        hint = "Type on the keyboard too: Enter, Backspace = DEL, Delete = CLEAR, ~ = (−), > = STO→"
        T.text(s, hint, f.small, T.DIM, topleft=(24, self.buttons[0][0].bottom + 14))
        if self.link.pending():
            T.text(s, "sending keys…", f.small, T.DIM, topright=(self.lcd.right, self.buttons[0][0].bottom + 14))
        self.draw_keys(now)

    def draw_keys(self, now):
        s, f = self.screen, self.fonts
        for rect, (label, name, l2, n2, la, na) in self.keys:
            if name == "<2nd>":
                colour = (214, 172, 70) if self.shift == "2nd" else (120, 98, 46)
            elif name == "<alpha>":
                colour = (110, 170, 110) if self.shift == "alpha" else (58, 92, 60)
            elif name == "ENTER" or label in "÷×−+" and label:
                colour = (52, 66, 90)
            elif label.isdigit() or label in (".", "(−)"):
                colour = (70, 74, 84)
            else:
                colour = (40, 44, 54)
            if self.flash and self.flash[0] == rect and now - self.flash[1] < 0.15:
                colour = tuple(min(255, c + 60) for c in colour)
            if name is None:
                colour = (30, 32, 38)
            pygame.draw.rect(s, colour, rect, border_radius=9)
            big = self.shift is None
            T.text(s, label, f.ui if big else f.small, T.FG if big else T.DIM,
                   center=(rect.centerx, rect.centery + 7))
            if l2:
                on = self.shift == "2nd"
                T.text(s, l2, f.small if on else f.tiny, (240, 200, 90) if on else (200, 165, 80),
                       topleft=(rect.x + 6, rect.y + 3))
            if la:
                on = self.shift == "alpha"
                T.text(s, la, f.small if on else f.tiny, (150, 220, 150) if on else (120, 180, 120),
                       topright=(rect.right - 6, rect.y + 3))
