"""Drawing pad (pygame, full screen in cage): paint with fingers (each finger draws its own line), or the mouse.

Tool bar: colours, brush size (S / M / L), eraser, undo, paper (dark / white), new, save, close.
Keys: Ctrl+Z undo, Ctrl+S save, Esc closes (asks nothing: every drawing is saved automatically on closing
if it has changed). Drawings are saved as PNG in ~/writing/drawings (so they are backed up with the writing).
"""
import os, time

import pygame

from pygame_ghost import draw_floating

SAVE_DIR = os.path.expanduser("~/writing/drawings")
BAR_H = 70
UI_BG, UI_BTN, UI_FG, ACCENT = (28, 31, 38), (46, 52, 66), (220, 224, 232), (97, 175, 239)
COLOURS = [(236, 239, 246), (40, 44, 52), (224, 108, 117), (229, 192, 123), (152, 195, 121), (86, 182, 194),
           (97, 175, 239), (198, 120, 221), (244, 180, 194), (171, 178, 191)]
PAPERS = {"dark": (22, 24, 29), "white": (250, 248, 242)}
SIZES = {"S": 4, "M": 10, "L": 24}
UNDO = 20


class Pad:
    def __init__(self, screen):
        self.screen = screen
        self.w, self.h = screen.get_size()
        self.canvas_rect = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H)
        self.paper = "dark"
        self.canvas = pygame.Surface(self.canvas_rect.size)
        self.canvas.fill(PAPERS[self.paper])
        self.colour, self.size, self.eraser = COLOURS[0], "M", False
        self.history, self.strokes = [], {}
        self.changed, self.saved_as, self.note, self.note_until = False, None, "", 0.0
        self.font = pygame.font.SysFont("Inter,DejaVu Sans", 20)
        self.running = True
        self.layout()

    def layout(self):
        self.buttons, x = [], 90
        for c in COLOURS:
            self.buttons.append((pygame.Rect(x, 13, 44, 44), ("colour", c))); x += 50
        x += 14
        for name in SIZES:
            self.buttons.append((pygame.Rect(x, 13, 44, 44), ("size", name))); x += 50
        x += 14
        for label, w in (("Eraser", 90), ("Undo", 80), ("Paper", 84), ("New", 70), ("Save", 74), ("Close", 80)):
            self.buttons.append((pygame.Rect(x, 13, w, 44), ("action", label))); x += w + 8

    # --- drawing -------------------------------------------------------------------------------
    def remember(self):
        self.history.append(self.canvas.copy())
        del self.history[:-UNDO]

    def ink(self):
        return PAPERS[self.paper] if self.eraser else self.colour

    def stroke_to(self, key, x, y):
        x, y = x - self.canvas_rect.x, y - self.canvas_rect.y
        width = SIZES[self.size] * (3 if self.eraser else 1)
        last = self.strokes.get(key)
        if last:
            pygame.draw.line(self.canvas, self.ink(), last, (x, y), width)
        pygame.draw.circle(self.canvas, self.ink(), (int(x), int(y)), width // 2)
        self.strokes[key] = (x, y)
        self.changed = True

    def start(self, key, x, y):
        if not self.strokes:
            self.remember()
        self.strokes[key] = None
        self.stroke_to(key, x, y)

    def end(self, key):
        self.strokes.pop(key, None)

    # --- actions -------------------------------------------------------------------------------
    def action(self, kind, value):
        if kind == "colour":
            self.colour, self.eraser = value, False
        elif kind == "size":
            self.size = value
        elif value == "Eraser":
            self.eraser = not self.eraser
        elif value == "Undo":
            self.undo()
        elif value == "Paper":
            self.remember()
            old, self.paper = PAPERS[self.paper], "white" if self.paper == "dark" else "dark"
            pixels = pygame.PixelArray(self.canvas)                 # swap the paper, keep the drawing
            pixels.replace(old, PAPERS[self.paper]); del pixels
            if self.colour == PAPERS[self.paper] or (self.paper == "white" and self.colour == COLOURS[0]):
                self.colour = COLOURS[1] if self.paper == "white" else COLOURS[0]
        elif value == "New":
            self.save(quiet=True)
            self.remember(); self.canvas.fill(PAPERS[self.paper])
            self.changed, self.saved_as = False, None
        elif value == "Save":
            self.save()
        elif value == "Close":
            self.close()

    def undo(self):
        if self.history:
            self.canvas = self.history.pop(); self.changed = True

    def save(self, quiet=False):
        if not self.changed:
            if not quiet:
                self.say("Nothing new to save")
            return
        os.makedirs(SAVE_DIR, exist_ok=True)
        self.saved_as = self.saved_as or os.path.join(SAVE_DIR, time.strftime("drawing-%Y-%m-%d-%H%M%S.png"))
        pygame.image.save(self.canvas, self.saved_as)
        self.changed = False
        if not quiet:
            self.say(f"Saved: writing/drawings/{os.path.basename(self.saved_as)}")

    def close(self):
        self.save(quiet=True)
        self.running = False

    def say(self, text):
        self.note, self.note_until = text, time.time() + 3

    # --- events --------------------------------------------------------------------------------
    def tap_bar(self, x, y):
        for rect, (kind, value) in self.buttons:
            if rect.collidepoint(x, y):
                self.action(kind, value)
                return True
        return False

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.close()
        elif e.type == pygame.KEYDOWN:
            ctrl = e.mod & pygame.KMOD_CTRL
            if e.key == pygame.K_ESCAPE:
                self.close()
            elif ctrl and e.key == pygame.K_z:
                self.undo()
            elif ctrl and e.key == pygame.K_s:
                self.save()
        elif e.type == pygame.FINGERDOWN:
            x, y = e.x * self.w, e.y * self.h
            if y < BAR_H:
                self.tap_bar(x, y)
            else:
                self.start(("f", e.finger_id), x, y)
        elif e.type == pygame.FINGERMOTION and ("f", e.finger_id) in self.strokes:
            self.stroke_to(("f", e.finger_id), e.x * self.w, max(BAR_H, e.y * self.h))
        elif e.type == pygame.FINGERUP:
            self.end(("f", e.finger_id))
        elif getattr(e, "touch", False):
            return                                          # SDL's copy of a touch as a mouse event
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if e.pos[1] < BAR_H:
                self.tap_bar(*e.pos)
            else:
                self.start("mouse", *e.pos)
        elif e.type == pygame.MOUSEMOTION and "mouse" in self.strokes:
            self.stroke_to("mouse", e.pos[0], max(BAR_H, e.pos[1]))
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.end("mouse")

    # --- screen --------------------------------------------------------------------------------
    def draw(self, now):
        s = self.screen
        s.blit(self.canvas, self.canvas_rect)
        pygame.draw.rect(s, UI_BG, (0, 0, self.w, BAR_H))
        draw_floating(s, 42, 8, 52, "happy" if self.changed else "calm", now, bob=2)
        for rect, (kind, value) in self.buttons:
            chosen = (kind == "colour" and value == self.colour and not self.eraser) or \
                     (kind == "size" and value == self.size) or (value == "Eraser" and self.eraser)
            if kind == "colour":
                pygame.draw.circle(s, value, rect.center, 18)
                pygame.draw.circle(s, ACCENT if chosen else (70, 76, 90), rect.center, 21, 3)
                continue
            pygame.draw.rect(s, ACCENT if chosen else UI_BTN, rect, border_radius=10)
            if kind == "size":
                pygame.draw.circle(s, UI_FG if not chosen else UI_BG, rect.center, max(2, SIZES[value] // 2 + 1))
            else:
                img = self.font.render(value, True, UI_BG if chosen else UI_FG)
                s.blit(img, img.get_rect(center=rect.center))
        if now < self.note_until:
            img = self.font.render(self.note, True, UI_FG)
            box = img.get_rect(midbottom=(self.w // 2, self.h - 20)).inflate(30, 16)
            pygame.draw.rect(s, UI_BG, box, border_radius=10)
            s.blit(img, img.get_rect(center=box.center))
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.draw(time.time())
            clock.tick(60)
        return 0
