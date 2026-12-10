"""The scanner screen (pygame, full screen in cage). Four steps:

live    the camera picture; the page is outlined when found. Capture (or hold still: Auto takes it), Finish, Close.
review  the straightened page: Keep, Retake, Turn, Clean/Colour, Corners (drag the four corners by hand).
reading the text of the kept pages is read in the background; Finish waits for it, then saves.
done    the text that was read, and where it was saved: New scan or Close.
Keys: Space = capture / keep, Esc = back (or close), Enter = keep.
"""
import os
import time

import cv2
import numpy as np
import pygame

import page
from ocr import Reader
from pygame_ghost import draw_floating
from store import Document
from view import (ACCENT, BAR_H, BG, DIM, FG, GOOD, PANEL, REC, WARN, Fonts, button, fit, outline, wrap)

STEADY_S = 1.3          # Auto: the page must stay still this long
TIPS = ["Hold the page up to the camera, flat, filling as much of the picture as you can.",
        "Small print? Hold the page sideways: the text comes out bigger. It is turned upright for you."]


class ScannerScreen:
    def __init__(self, screen, camera, root=None):
        self.screen, self.camera = screen, camera
        self.w, self.h = screen.get_size()
        self.fonts = Fonts()
        self.area = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H - 44)
        self.root = root
        self.new_document()
        self.auto, self.running = True, True
        self.corners, self.steady_since, self.last_count = None, None, -1
        self.frame = self.shot = self.flat = None
        self.drag_corner, self.saved_path, self.message = None, None, ""
        self.buttons, self.switch = [], None

    def new_document(self):
        self.doc = Document(self.root) if self.root else Document()
        self.reader = Reader()
        self.state, self.colour, self.turns = "live", False, 0
        self.message, self.closing, self.steady_since = "", False, None

    # --- actions --------------------------------------------------------------------------------
    def capture(self):
        if self.frame is None:
            return
        self.shot = self.frame.copy()
        self.shot_corners = self.corners if self.corners is not None else self.default_corners()
        self.turns, self.colour = 0, False
        self.make_flat()
        self.state = "review"

    def default_corners(self):
        h, w = self.shot.shape[:2]
        return np.float32([[w * .1, h * .05], [w * .9, h * .05], [w * .9, h * .95], [w * .1, h * .95]])

    def make_flat(self):
        straight = page.straighten(self.shot, self.shot_corners)
        self.flat_colour = page.rotate(straight, self.turns)
        self.flat = page.rotate(page.clean(straight), self.turns)

    def keep(self):
        image = self.flat_colour if self.colour else self.flat
        n = self.doc.add(image, self.flat, self.turns)
        self.reader.add(n, self.flat)
        self.message = f"Page {n} kept. Hold up the next page, or press Finish."
        self.state, self.steady_since = "live", None

    def retake(self):
        self.state, self.steady_since = "live", None

    def turn(self):
        self.turns = (self.turns + 1) % 4
        self.make_flat()

    def toggle_colour(self):
        self.colour = not self.colour

    def adjust(self):
        self.state = "corners"

    def corners_done(self):
        self.shot_corners = page.order(self.shot_corners)
        self.make_flat()
        self.state = "review"

    def finish(self):
        if self.doc.pages:
            self.state = "reading"
        else:
            self.close()

    def close(self):
        if self.doc.pages and self.state not in ("done", "reading"):
            self.state, self.closing = "reading", True          # save what was kept, then close
            return
        self.running = False

    def to_portraits(self):
        if not self.doc.pages:
            self.switch, self.running = "portrait", False
        else:
            self.message = "Finish this scan first, then try Portraits."

    def toggle_auto(self):
        self.auto = not self.auto
        self.steady_since = None

    # --- every frame --------------------------------------------------------------------------------
    def update(self, now):
        if self.state == "live":
            frame, count = self.camera.latest()
            if frame is not None and count != self.last_count:
                self.last_count, self.frame = count, frame
                found = page.find_page(frame)
                if found is not None and self.corners is not None and \
                        np.abs(found - self.corners).max() < 0.015 * frame.shape[1]:
                    self.steady_since = self.steady_since or now
                else:
                    self.steady_since = now if found is not None else None
                self.corners = found
                if self.auto and self.steady_since and now - self.steady_since > STEADY_S:
                    self.capture()
        elif self.state == "reading" and self.reader.pending() == 0:
            self.saved_path = self.doc.save(self.reader.results)
            if self.closing:
                self.running = False
            self.state = "done"

    # --- input -----------------------------------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.close()
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                {"review": self.retake, "corners": self.corners_done}.get(self.state, self.close)()
            elif k in (pygame.K_SPACE, pygame.K_RETURN):
                {"live": self.capture, "review": self.keep, "corners": self.corners_done,
                 "done": self.close}.get(self.state, lambda: None)()
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            x, y = self.pos(e)
            for rect, _, fn, enabled in self.buttons:
                if enabled and rect.collidepoint(x, y):
                    fn(); return
            if self.state == "corners":
                pts = [self.to_screen(p) for p in self.shot_corners]
                d = [np.hypot(px - x, py - y) for px, py in pts]
                if min(d) < 60:
                    self.drag_corner = int(np.argmin(d))
        elif e.type in (pygame.MOUSEMOTION, pygame.FINGERMOTION) and self.drag_corner is not None:
            x, y = self.pos(e)
            self.shot_corners = self.shot_corners.copy()
            self.shot_corners[self.drag_corner] = self.from_screen(x, y)
        elif e.type in (pygame.MOUSEBUTTONUP, pygame.FINGERUP):
            self.drag_corner = None

    def pos(self, e):
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            return e.x * self.w, e.y * self.h
        return e.pos

    def to_screen(self, p):
        return self.place.x + p[0] * self.k, self.place.y + p[1] * self.k

    def from_screen(self, x, y):
        h, w = self.shot.shape[:2]
        return (min(w - 1, max(0, (x - self.place.x) / self.k)), min(h - 1, max(0, (y - self.place.y) / self.k)))

    # --- drawing --------------------------------------------------------------------------------------------
    def bar(self, now, items):
        """items: (label, action, colour or None, enabled) from the right."""
        s, f = self.screen, self.fonts
        pygame.draw.rect(s, PANEL, (0, 0, self.w, BAR_H))
        mood = {"reading": "calm", "done": "happy"}.get(self.state, "happy" if self.corners is not None else "calm")
        draw_floating(s, 36, 8, 46, mood, now, bob=2)
        title = "Page scanner" + (f"  ·  {len(self.doc.pages)} page{'s' if len(self.doc.pages) != 1 else ''}"
                                  if self.doc.pages else "")
        s.blit(f.title.render(title, True, FG), (72, BAR_H // 2 - 14))
        self.buttons, x = [], self.w - 12
        for label, fn, colour, enabled in items:
            width = max(96, f.ui.size(label)[0] + 36)
            x -= width
            r = pygame.Rect(x, 9, width, BAR_H - 18)
            button(s, f, r, label, colour or (46, 52, 66), BG if colour else FG, enabled)
            self.buttons.append((r, label, fn, enabled))
            x -= 10

    def foot(self, text, colour=DIM):
        pygame.draw.rect(self.screen, PANEL, (0, self.h - 44, self.w, 44))
        self.screen.blit(self.fonts.ui.render(text, True, colour), (16, self.h - 34))

    def draw(self, now):
        self.screen.fill(BG)
        getattr(self, "draw_" + self.state)(now)
        pygame.display.flip()

    def draw_live(self, now):
        if self.camera.error:
            self.foot(self.camera.error, REC)
        elif self.frame is None:
            self.foot("Starting the camera…")
        else:
            surf, self.place, self.k = fit(self.frame, self.area)
            self.screen.blit(surf, self.place)
            if self.corners is not None:
                steady = self.steady_since and now - self.steady_since > 0.4
                outline(self.screen, [self.to_screen(p) for p in self.corners], GOOD if steady else WARN)
            if self.auto and self.steady_since and self.corners is not None:
                left = max(0.0, STEADY_S - (now - self.steady_since))
                self.foot(f"Page found. Hold still… {left:.1f}", GOOD)
            elif self.message:
                self.foot(self.message, ACCENT)
            else:
                self.foot(TIPS[int(now / 6) % 2])
        self.bar(now, [("Close", self.close, None, True), ("Portraits", self.to_portraits, None, True),
                       ("Finish", self.finish, None, bool(self.doc.pages)),
                       ("Auto: on" if self.auto else "Auto: off", self.toggle_auto, None, True),
                       ("Capture", self.capture, ACCENT, self.frame is not None)])

    def draw_review(self, now):
        show = self.flat_colour if self.colour else self.flat
        box = self.area.inflate(-40, -20)
        surf, r, _ = fit(show, box)
        self.screen.blit(surf, r)
        self.foot("Is the page straight and readable? Keep it, or Retake. Corners: fix the edges by hand.")
        self.bar(now, [("Keep page", self.keep, GOOD, True), ("Retake", self.retake, None, True),
                       ("Turn", self.turn, None, True), ("Colour" if not self.colour else "Clean", self.toggle_colour,
                                                         None, True), ("Corners", self.adjust, None, True)])

    def draw_corners(self, now):
        surf, self.place, self.k = fit(self.shot, self.area)
        self.screen.blit(surf, self.place)
        outline(self.screen, [self.to_screen(p) for p in self.shot_corners], ACCENT, 3)
        for p in self.shot_corners:
            pygame.draw.circle(self.screen, ACCENT, tuple(map(int, self.to_screen(p))), 22, 3)
        self.foot("Drag the four circles onto the corners of the page, then press Done.")
        self.bar(now, [("Done", self.corners_done, ACCENT, True)])

    def draw_reading(self, now):
        n, left = len(self.doc.pages), self.reader.pending()
        draw_floating(self.screen, self.w // 2 - 50, self.h // 2 - 150, 110, "calm", now, bob=8)
        msg = f"Reading the text… page {n - left + 1} of {n}"
        img = self.fonts.big.render(msg, True, FG)
        self.screen.blit(img, img.get_rect(center=(self.w // 2, self.h // 2 + 20)))
        self.foot("Each page takes a few seconds (sideways pages a little longer).")
        self.bar(now, [])

    def draw_done(self, now):
        rel = self.saved_path.replace(os.path.expanduser("~") + "/", "")
        text = open(self.saved_path).read()
        body = [l for l in text.splitlines() if not l.startswith("![")]
        x, y, width = 60, BAR_H + 20, self.w - 120
        for line in wrap(self.fonts.text, "\n".join(body), width)[:27]:
            self.screen.blit(self.fonts.text.render(line, True, FG), (x, y)); y += 22
        self.foot(f"Saved in {rel}, with the page pictures in writing/scans/images.", GOOD)
        self.bar(now, [("Close", self.close, None, True), ("New scan", self.new_document, ACCENT, True)])

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            now = time.time()
            self.update(now)
            self.draw(now)
            clock.tick(15)
        return 0
