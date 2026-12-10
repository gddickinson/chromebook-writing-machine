"""Calculator screen (pygame, full screen in cage): display, 5x8 touch keypad, history tape, ghost.

Touch or click the keys, or type: digits, + - * / ^ ( ) . ! %, letters for functions (sin, sqrt…).
Enter or = works it out; Backspace deletes; Delete clears; Esc clears, then closes.
The answer shows as you type (grey); after =, typing a number starts afresh and typing an operator
carries on from the answer. Tap a line on the tape to use that answer. Deg/Rad switches angles.
TI-84 (ti_panel.py) sends the answer to a letter on a plugged-in TI-84, or brings its numbers here.
"""
import re, time

import pygame

import history
from engine import CalcError, evaluate, fmt
from keypad import OPERATORS, ROWS, TYPED
from pygame_ghost import draw_floating
from ti_panel import TIPanel

BG, PANEL, FG, DIM, ACCENT = (20, 22, 28), (36, 40, 50), (220, 224, 232), (120, 126, 140), (97, 175, 239)
WARM, SOFT_RED = (229, 192, 123), (224, 108, 117)
KEY_COLOURS = {"num": (52, 57, 70), "op": (44, 62, 84), "fn": (38, 42, 52), "eq": ACCENT, "clear": (78, 52, 58)}
BAR_H, TAPE_W = 64, 400


class Calculator:
    def __init__(self, screen):
        self.screen = screen
        self.w, self.h = screen.get_size()
        f = "Inter,DejaVu Sans"
        self.f_key = pygame.font.SysFont(f, 30)
        self.f_small = pygame.font.SysFont(f, 20)
        self.f_expr = pygame.font.SysFont(f, 36)
        self.f_big = pygame.font.SysFont(f, 64, bold=True)
        self.f_title = pygame.font.SysFont(f, 26, bold=True)
        self.expr, self.preview, self.error = "", "", ""
        self.ans, self.fresh, self.degrees = 0.0, False, True
        self.tape = history.load()
        if self.tape:
            self.ans = self.tape[0]["value"]
        self.flash, self.mood_until, self.mood = None, 0.0, "happy"
        self.last_input, self.running = time.time(), True
        self.ti = TIPanel(self)
        self.layout()

    # --- layout ---------------------------------------------------------------------------
    def layout(self):
        pad_w = self.w - TAPE_W - 36
        self.display = pygame.Rect(12, BAR_H + 10, pad_w, 190)
        top = self.display.bottom + 12
        rows, cols = len(ROWS), len(ROWS[0])
        kw, kh = (pad_w - (cols - 1) * 8) / cols, (self.h - top - 12 - (rows - 1) * 8) / rows
        self.keys = []
        for r, row in enumerate(ROWS):
            for c, (label, action, kind) in enumerate(row):
                rect = pygame.Rect(int(12 + c * (kw + 8)), int(top + r * (kh + 8)), int(kw), int(kh))
                self.keys.append((rect, label, action, kind))
        self.tape_rect = pygame.Rect(self.w - TAPE_W - 12, BAR_H + 10, TAPE_W, self.h - BAR_H - 22)
        y, h = 10, BAR_H - 20
        self.bar = [(pygame.Rect(self.w - 100, y, 88, h), "Close", self.quit),
                    (pygame.Rect(self.w - 300, y, 190, h), "Clear tape", self.clear_tape),
                    (pygame.Rect(self.w - 430, y, 120, h), "angle", self.toggle_angle),
                    (pygame.Rect(self.w - 540, y, 100, h), "TI-84", lambda: self.ti.toggle())]

    # --- input ------------------------------------------------------------------------------
    def press_key(self, action):
        self.last_input = time.time()
        if action == "<ac>":
            self.expr, self.error, self.fresh = "", "", False
        elif action == "<del>":
            self.delete()
        elif action == "<eq>":
            self.equals()
            return
        elif action == "<neg>":
            self.negate()
        else:
            self.insert(action)
        self.update_preview()

    def insert(self, text):
        if self.fresh:                         # after "=": numbers start afresh, operators carry on
            self.expr = "Ans" if text[0] in OPERATORS or text[0] in "!%" else ""
            self.fresh = False
        self.error = ""
        self.expr += text

    def delete(self):
        self.fresh, self.error = False, ""
        m = re.search(r"(asin|acos|atan|sin|cos|tan|log2|log|ln|sqrt|√|Ans)\($|Ans$|\^\(−1\)$|×10\^$", self.expr)
        self.expr = self.expr[:m.start()] if m else self.expr[:-1]

    def negate(self):
        self.fresh = False
        m = re.search(r"\(−([\d.]+)\)$", self.expr)
        if m:
            self.expr = self.expr[:m.start()] + m.group(1)
            return
        m = re.search(r"[\d.]+$", self.expr)
        self.expr = self.expr[:m.start()] + f"(−{m.group(0)})" if m else self.expr + "−"

    def update_preview(self):
        self.preview = ""
        if self.expr and not self.fresh:
            try:
                v = evaluate(self.expr, self.degrees, self.ans)
                shown = fmt(v)
                if shown != self.expr.replace("−", "-"):
                    self.preview = shown
            except CalcError:
                pass

    def equals(self):
        if not self.expr or self.fresh:
            return
        try:
            v = evaluate(self.expr, self.degrees, self.ans)
        except CalcError as e:
            self.error, self.preview = str(e), ""
            self.set_mood("surprised", 2.5)
            return
        shown = fmt(v)
        self.expr += ")" * max(0, self.expr.count("(") - self.expr.count(")"))   # close what was left open
        self.tape = history.add(self.tape, self.expr, v, shown)
        self.ans, self.preview, self.fresh = v, shown, True
        self.set_mood("wink" if v == 42 else "happy", 2.0)

    def use_tape(self, entry):
        self.use_value(entry["value"])

    def use_value(self, value):
        text = repr(value) if value != int(value) else str(int(value))
        text = text.replace("-", "−")
        if self.fresh or not self.expr:
            self.expr, self.fresh = text, False
        else:
            self.expr += text
        self.update_preview()

    def toggle_angle(self):
        self.degrees = not self.degrees
        self.update_preview()

    def clear_tape(self):
        self.tape = []
        history.save(self.tape)

    def quit(self):
        self.running = False

    def set_mood(self, mood, seconds):
        self.mood, self.mood_until = mood, time.time() + seconds

    # --- events -----------------------------------------------------------------------------
    def tap(self, x, y):
        for rect, label, fn in self.bar:
            if rect.collidepoint(x, y):
                fn(); return
        if self.ti.open and self.ti.tap(x, y):
            return
        for rect, label, action, kind in self.keys:
            if rect.collidepoint(x, y):
                self.flash = (rect, time.time())
                self.press_key(action); return
        for rect, entry in getattr(self, "tape_hits", []):
            if rect.collidepoint(x, y):
                self.use_tape(entry); return

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.FINGERDOWN:
            self.tap(e.x * self.w, e.y * self.h)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not getattr(e, "touch", False):
            self.tap(*e.pos)
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.press_key("<eq>")
            elif e.key == pygame.K_BACKSPACE:
                self.press_key("<del>")
            elif e.key == pygame.K_DELETE:
                self.press_key("<ac>")
            elif e.key == pygame.K_ESCAPE:
                if self.expr or self.error:
                    self.press_key("<ac>")
                else:
                    self.running = False
        elif e.type == pygame.TEXTINPUT:
            ch = e.text
            if ch == "=":
                self.press_key("<eq>")
            elif ch in "0123456789.()+^!%,*/-" or ch.isalpha():
                self.press_key(TYPED.get(ch, ch))

    # --- drawing ----------------------------------------------------------------------------
    def text(self, s, font, colour, **pos):
        img = font.render(s, True, colour)
        self.screen.blit(img, img.get_rect(**pos))
        return img

    def fit(self, s, font, width):
        """Long expressions: show the end, with … in front."""
        if font.size(s)[0] <= width:
            return s
        while s and font.size("…" + s)[0] > width:
            s = s[1:]
        return "…" + s

    def draw(self, now):
        s = self.screen
        s.fill(BG)
        pygame.draw.rect(s, (28, 31, 38), (0, 0, self.w, BAR_H))
        draw_floating(s, 44, 6, 50, "happy", now, bob=2)
        self.text("Calculator", self.f_title, FG, midleft=(80, BAR_H // 2))
        for rect, label, fn in self.bar:
            lbl = ("Degrees" if self.degrees else "Radians") if label == "angle" else label
            pygame.draw.rect(s, PANEL, rect, border_radius=10)
            self.text(lbl, self.f_small, FG, center=rect.center)
        # display
        d = self.display
        pygame.draw.rect(s, (14, 16, 20), d, border_radius=16)
        mood = self.mood if now < self.mood_until else ("sleepy" if now - self.last_input > 90 else "calm")
        draw_floating(s, d.x + 70, d.y + 30, 120, mood, now, bob=5)
        right = d.right - 24
        self.text(self.fit(self.expr or "0", self.f_expr, d.w - 190), self.f_expr, DIM if self.fresh else FG,
                  topright=(right, d.y + 22))
        if self.error:
            self.text(self.error, self.f_expr, SOFT_RED, bottomright=(right, d.bottom - 26))
        elif self.preview:
            colour = FG if self.fresh else DIM
            shown = ("= " if self.fresh else "") + self.preview
            self.text(self.fit(shown, self.f_big, d.w - 190), self.f_big, colour, bottomright=(right, d.bottom - 16))
        self.text("deg" if self.degrees else "rad", self.f_small, DIM, bottomleft=(d.x + 150, d.bottom - 14))
        # keys
        for rect, label, action, kind in self.keys:
            colour = KEY_COLOURS[kind]
            if self.flash and self.flash[0] == rect and now - self.flash[1] < 0.12:
                colour = tuple(min(255, c + 50) for c in colour)
            pygame.draw.rect(s, colour, rect, border_radius=14)
            self.text(label, self.f_key, BG if kind == "eq" else FG, center=rect.center)
        self.draw_tape()
        if self.ti.open:
            self.ti.draw(s, (self.f_small, self.f_title), self.tape_rect)
        pygame.display.flip()

    def draw_tape(self):
        s, r = self.screen, self.tape_rect
        pygame.draw.rect(s, (28, 31, 38), r, border_radius=16)
        self.text("Tape  (tap an answer to use it)", self.f_small, DIM, topleft=(r.x + 18, r.y + 14))
        self.tape_hits, y = [], r.y + 50
        if not self.tape:
            self.text("Your sums will appear here.", self.f_small, DIM, topleft=(r.x + 18, y))
        for entry in self.tape:
            if y + 70 > r.bottom:
                break
            row = pygame.Rect(r.x + 8, y, r.w - 16, 66)
            self.text(self.fit(entry["expr"], self.f_small, r.w - 40), self.f_small, DIM, topright=(r.right - 20, y + 4))
            self.text(self.fit("= " + entry["shown"], self.f_expr, r.w - 40), self.f_expr, FG,
                      topright=(r.right - 20, y + 26))
            self.tape_hits.append((row, entry))
            y += 74

    def run(self):
        clock = pygame.time.Clock()
        pygame.key.start_text_input()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.draw(time.time())
            clock.tick(30)
        return 0

