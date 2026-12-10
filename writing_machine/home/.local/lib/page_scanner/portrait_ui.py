"""Funny portraits (pygame): a live funhouse mirror from the webcam, then a photo you can restyle and save.

live   the camera, already distorted. Scanner warp (the scanner's accident, unchanged) straightens whatever outline it
       finds; the other styles are mirrored like a mirror and follow your face (or tap to place it).
       Take photo counts 3-2-1. Style buttons along the bottom; Look (Colour / Sketch); Strength 1-3; Pages = scanner.
photo  the picture taken: try other styles and looks on it, Save (to ~/writing/portraits), or Again.
Keys: Space = take photo / again, S = save, Esc = back (or close), left / right = style.
"""
import datetime as dt
import os
import time

import cv2
import pygame

import funhouse as F
from pygame_ghost import draw_floating
from view import ACCENT, BAR_H, BG, DIM, FG, GOOD, PANEL, WARN, Fonts, button, fit

SAVE_DIR = os.path.expanduser("~/writing/portraits")
PREVIEW_W = 640                          # live effects are worked out at this width (fast enough on the Celeron)


class PortraitScreen:
    def __init__(self, screen, camera, save_dir=SAVE_DIR):
        self.screen, self.camera, self.save_dir = screen, camera, save_dir
        self.w, self.h = screen.get_size()
        self.fonts = Fonts()
        self.area = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H - 84)
        self.style, self.look, self.strength = "Scanner warp", "Sketch", 2
        self.state, self.running, self.switch = "live", True, None
        self.face, self.pinned_until, self.last_count, self.frame = None, 0.0, -1, None
        self.countdown_at, self.photo, self.result, self.message = None, None, None, ""
        self.buttons, self.place, self.frames = [], None, 0
        self.raw_corners = None

    # --- actions --------------------------------------------------------------------------------
    def close(self): self.running = False
    def to_pages(self): self.switch, self.running = "scanner", False
    def next_look(self): self.look = "Colour" if self.look == "Sketch" else "Sketch"; self.restyle()
    def next_strength(self): self.strength = self.strength % 3 + 1; self.restyle()

    def set_style(self, s):
        self.style = s
        self.restyle()

    def step_style(self, k):
        self.set_style(F.STYLES[(F.STYLES.index(self.style) + k) % len(F.STYLES)])

    def take(self):
        if self.state == "photo":
            self.state, self.message = "live", ""
        elif self.frame is not None and self.countdown_at is None:
            self.countdown_at = time.time() + 3

    def snap(self):
        self.countdown_at = None
        self.raw = self.frame.copy()                       # Scanner warp uses the picture as the scanner sees it
        self.photo = cv2.flip(self.raw, 1)
        self.photo_face = self.centre(self.photo.shape[1])
        self.state = "photo"
        self.restyle()

    def restyle(self):
        if self.state == "photo" and self.photo is not None:
            (cx, cy), r = self.photo_face
            if self.style == "Scanner warp":
                out, self.raw_corners = F.scanner_warp(self.raw)
                self.message = "" if out is not None else "No outline found in this photo: try another style or Again."
                out = self.raw if out is None else out
            else:
                out = F.warp(self.photo, self.style, (cx, cy), r, self.strength, phase=1.3)
            self.result = F.sketch(out) if self.look == "Sketch" else out

    def save(self):
        if self.result is None:
            return
        os.makedirs(self.save_dir, exist_ok=True)
        name = dt.datetime.now().strftime("portrait-%Y-%m-%d-%H%M%S.jpg")
        cv2.imwrite(os.path.join(self.save_dir, name), self.result, [cv2.IMWRITE_JPEG_QUALITY, 88])
        self.message = f"Saved: writing/portraits/{name}"

    # --- the face: found automatically, or placed by a tap ----------------------------------------------
    def centre(self, width):
        """((cx, cy), radius) scaled to a picture `width` wide (from the 1280-wide camera frame)."""
        k = width / (self.frame.shape[1] if self.frame is not None else width)
        if self.face:
            cx, cy, size = self.face
            return (cx * k, cy * k), size * k / 2
        fw, fh = self.frame.shape[1], self.frame.shape[0]
        return (fw * 0.5 * k, fh * 0.42 * k), fh * 0.22 * k

    def update(self, now):
        frame, count = self.camera.latest()
        if frame is None or count == self.last_count:
            return
        self.last_count, self.frame = count, frame
        self.frames += 1
        if now > self.pinned_until and self.frames % 3 == 0:     # follow the face, smoothly
            small = cv2.flip(cv2.resize(frame, (PREVIEW_W, PREVIEW_W * frame.shape[0] // frame.shape[1])), 1)
            found = F.find_face(small)
            if found:
                k = frame.shape[1] / PREVIEW_W
                found = (found[0] * k, found[1] * k, found[2] * k)
                self.face = found if not self.face else tuple(0.6 * a + 0.4 * b for a, b in zip(self.face, found))
        if self.countdown_at and now >= self.countdown_at:
            self.snap()

    # --- input ----------------------------------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.close()
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.take() if self.state == "photo" else self.close()
            elif k == pygame.K_SPACE:
                self.take()
            elif k == pygame.K_s:
                self.save()
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                self.step_style(1 if k == pygame.K_RIGHT else -1)
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            x, y = (e.x * self.w, e.y * self.h) if e.type == pygame.FINGERDOWN else e.pos
            for rect, _, fn, enabled in self.buttons:
                if enabled and rect.collidepoint(x, y):
                    fn(); return
            if self.state == "live" and self.place and self.place.collidepoint(x, y) and self.frame is not None:
                k = self.frame.shape[1] / self.place.w                  # tap: put the effect here for 10 s
                size = self.face[2] if self.face else self.frame.shape[0] * 0.44
                self.face = ((x - self.place.x) * k, (y - self.place.y) * k, size)
                self.pinned_until = time.time() + 10

    # --- drawing ----------------------------------------------------------------------------------------
    def add_button(self, rect, label, fn, colour=None, enabled=True, active=False):
        button(self.screen, self.fonts, rect, label, colour or (ACCENT if active else (46, 52, 66)),
               BG if (colour or active) else FG, enabled)
        self.buttons.append((rect, label, fn, enabled))

    def draw(self, now):
        s, f = self.screen, self.fonts
        s.fill(BG)
        self.buttons = []
        if self.state == "live":
            self.draw_live(now)
        else:
            surf, r, _ = fit(self.result, self.area.inflate(-20, -10))
            s.blit(surf, r)
            if self.style == "Scanner warp":
                self.draw_inset(self.raw, self.raw_corners)
        pygame.draw.rect(s, PANEL, (0, 0, self.w, BAR_H))
        draw_floating(s, 36, 8, 46, "surprised" if self.state == "photo" else "happy", now, bob=2)
        s.blit(f.title.render("Funny portraits", True, FG), (72, BAR_H // 2 - 14))
        x = self.w - 12
        items = [("Close", self.close, None), ("Pages", self.to_pages, None),
                 (f"Strength {self.strength}", self.next_strength, None), (f"Look: {self.look}", self.next_look, None)]
        items += [("Again", self.take, None), ("Save", self.save, GOOD)] if self.state == "photo" else \
                 [("Take photo", self.take, ACCENT)]
        for label, fn, colour in items:
            width = max(96, f.ui.size(label)[0] + 36)
            x -= width + 10
            self.add_button(pygame.Rect(x, 9, width, BAR_H - 18), label, fn, colour, self.frame is not None)
        bw = (self.w - 24 - 8 * (len(F.STYLES) - 1)) // len(F.STYLES)
        for i, st in enumerate(F.STYLES):                       # style buttons along the bottom
            r = pygame.Rect(12 + i * (bw + 8), self.h - 74, bw, 62)
            self.add_button(r, st, lambda st=st: self.set_style(st), active=st == self.style)
        if self.message:
            img = f.ui.render(self.message, True, GOOD)
            s.blit(img, img.get_rect(midbottom=(self.w // 2, self.h - 84)))
        pygame.display.flip()

    def draw_live(self, now):
        s, f = self.screen, self.fonts
        if self.camera.error or self.frame is None:
            msg = self.camera.error or "Starting the camera…"
            s.blit(f.big.render(msg, True, DIM), (self.w // 2 - 200, self.h // 2 - 20))
            return
        small = cv2.resize(self.frame, (PREVIEW_W, PREVIEW_W * self.frame.shape[0] // self.frame.shape[1]))
        if self.style == "Scanner warp":                   # as the scanner sees it: not mirrored, not centred
            out, corners = F.scanner_warp(small, 700)
            out = small if out is None else out
        else:
            (cx, cy), r = self.centre(PREVIEW_W)
            out = F.warp(cv2.flip(small, 1), self.style, (cx, cy), r, self.strength, phase=now * 3)
        if self.look == "Sketch":
            out = F.sketch(out)
        surf, self.place, _ = fit(out, self.area)
        s.blit(surf, self.place)
        if self.style == "Scanner warp":
            self.draw_inset(small, corners)
        if self.countdown_at:
            n = int(self.countdown_at - now) + 1
            big = pygame.font.SysFont("Inter,DejaVu Sans", 200, bold=True)
            img = big.render(str(n), True, WARN)
            s.blit(img, img.get_rect(center=self.place.center))
        else:
            hint = ("The scanner looks for an outline to straighten: move about to change it" if self.style == "Scanner warp"
                    else "Tap the picture to move the effect" if self.face is None
                    else "Following your face (tap to move it)")
            s.blit(f.small.render(hint, True, DIM), (16, self.h - 106))

    def draw_inset(self, img, corners):
        """Scanner warp: the camera as a mirror, small, with the outline the scanner found (green), so you can
        see which edges it is stretching and move until you like them."""
        h, w = img.shape[:2]
        iw = 340
        k = iw / w
        box = pygame.Rect(self.w - iw - 14, self.area.bottom - int(h * k) - 8, iw, int(h * k))
        pic = cv2.flip(cv2.resize(img, (iw, box.h)), 1)
        surf, _, _ = fit(pic, box)
        self.screen.blit(surf, box)
        pygame.draw.rect(self.screen, FG, box.inflate(4, 4), 2, border_radius=4)
        if corners is not None:
            pts = [(float(box.right - x * k), float(box.y + y * k)) for x, y in corners]   # mirrored like the picture
            pygame.draw.lines(self.screen, GOOD, True, pts, 3)
            for p in pts:
                pygame.draw.circle(self.screen, GOOD, (int(p[0]), int(p[1])), 5)
        else:
            img_t = self.fonts.small.render("no outline found", True, WARN)
            self.screen.blit(img_t, img_t.get_rect(center=box.center))

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            now = time.time()
            self.update(now)
            self.draw(now)
            clock.tick(12)
        return 0
