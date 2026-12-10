"""The sky screen (pygame, full screen in cage): the dome on the left, what's up on the right.

Touch: tap a star or planet to name it; drag round the dome to turn (the direction you face goes to the bottom).
Buttons: −1 h, Now, +1 h, Tonight (9 pm), Turn, Lines, Close. Keys: ← → hours, ↑ ↓ turn, N now, L lines, Esc closes.
"""
import datetime as dt
import math
import time

import pygame

import astro
import events
import place
from chart import SkyChart, draw_moon
from location import Locator
from pygame_ghost import draw_floating

BAR_H = 60
FG, DIM, PANEL, ACCENT, WARN, BG = (220, 224, 232), (130, 138, 152), (30, 34, 44), (97, 175, 239), (229, 192, 123), (22, 24, 29)


class SkyScreen:
    def __init__(self, screen, locator=None, now=None):
        self.screen = screen
        self.w, self.h = screen.get_size()
        f = "Inter,DejaVu Sans"
        self.fonts = {"ui": pygame.font.SysFont(f, 20), "title": pygame.font.SysFont(f, 24, bold=True),
                      "big": pygame.font.SysFont(f, 26, bold=True), "small": pygame.font.SysFont(f, 17),
                      "star": pygame.font.SysFont(f, 14), "con": pygame.font.SysFont(f, 12, italic=True),
                      "planet": pygame.font.SysFont(f, 16, bold=True), "compass": pygame.font.SysFont(f, 18, bold=True)}
        side = self.h - BAR_H
        self.dome = pygame.Rect(0, BAR_H, min(side + 40, self.w // 2 + 60), side)
        self.panel = pygame.Rect(self.dome.right + 10, BAR_H + 14, self.w - self.dome.right - 30, side - 28)
        self.chart = SkyChart(self.fonts)
        self.locator = locator or Locator().start()
        self.fixed_now = now                     # screenshots: a fixed "now"
        self.offset_h, self.facing, self.lines = 0, 180.0, True
        self.tapped, self.drag, self.dirty, self.running = None, None, True, True
        self.cache = pygame.Surface(self.dome.size)
        self.bodies, self.drawn_at, self.where = [], 0.0, None
        self.day_info = {}
        y, h, x = 8, BAR_H - 16, self.w - 12
        self.buttons = []
        for label, width, fn in (("Close", 88, self.close), ("Lines", 82, self.toggle_lines), ("Turn", 76, self.turn),
                                 ("Tonight", 100, self.tonight), ("+1 h", 70, lambda: self.shift(1)),
                                 ("Now", 70, self.now_btn), ("−1 h", 70, lambda: self.shift(-1))):
            x -= width
            self.buttons.append((pygame.Rect(x, y, width, h), label, fn))
            x -= 10

    # --- time and place -------------------------------------------------------------------------
    def now(self):
        return self.fixed_now or dt.datetime.now().astimezone()

    def when(self):
        return self.now() + dt.timedelta(hours=self.offset_h)

    def location(self):
        fix = self.locator.fix()
        if fix and fix.get("lat") is not None:
            key = (round(fix["lat"], 2), round(fix["lon"], 2), fix["source"])
            if key != getattr(self, "_fix_key", None):
                self._fix_key = key
                place.remember(fix)
                self.dirty = True
            return fix
        return place.last_place()

    # --- actions ----------------------------------------------------------------------------------
    def close(self): self.running = False
    def toggle_lines(self): self.lines = not self.lines; self.dirty = True
    def turn(self): self.facing = (self.facing + 90) % 360; self.dirty = True
    def shift(self, h): self.offset_h += h; self.dirty = True; self.tapped = None
    def now_btn(self): self.offset_h = 0; self.dirty = True; self.tapped = None

    def tonight(self):
        n = self.now()
        target = n.replace(hour=21, minute=0, second=0, microsecond=0)
        if n.hour >= 21 or n.hour < 4:
            target = n.replace(minute=0, second=0, microsecond=0)
        self.offset_h = round((target - n).total_seconds() / 3600)
        self.dirty = True

    # --- input -------------------------------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.close()
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE: self.close()
            elif k == pygame.K_LEFT: self.shift(-1)
            elif k == pygame.K_RIGHT: self.shift(1)
            elif k == pygame.K_UP: self.facing = (self.facing + 45) % 360; self.dirty = True
            elif k == pygame.K_DOWN: self.facing = (self.facing - 45) % 360; self.dirty = True
            elif k == pygame.K_n: self.now_btn()
            elif k == pygame.K_l: self.toggle_lines()
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            x, y = self.pos(e)
            for rect, _, fn in self.buttons:
                if rect.collidepoint(x, y):
                    fn(); return
            if self.dome.collidepoint(x, y):
                self.drag = (x, y, self.angle(x, y), self.facing, False)
        elif e.type in (pygame.MOUSEMOTION, pygame.FINGERMOTION) and self.drag:
            x, y = self.pos(e)
            x0, y0, a0, f0, moved = self.drag
            if moved or math.hypot(x - x0, y - y0) > 14:
                self.facing = (f0 - (self.angle(x, y) - a0)) % 360
                self.drag = (x0, y0, a0, f0, True); self.dirty = True
        elif e.type in (pygame.MOUSEBUTTONUP, pygame.FINGERUP) and self.drag:
            x, y = self.pos(e)
            if not self.drag[4]:
                self.tapped = self.chart.nearest(x, y)
            self.drag = None

    def pos(self, e):
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            return e.x * self.w, e.y * self.h
        return e.pos

    def angle(self, x, y):
        return math.degrees(math.atan2(x - self.dome.centerx, y - self.dome.centery))

    # --- drawing -------------------------------------------------------------------------------------
    def draw(self, now_s):
        s = self.screen
        fix = self.location()
        if self.offset_h == 0 and now_s - self.drawn_at > 30:
            self.dirty = True
        if self.dirty:
            s.fill(BG)
            self.cache.fill(BG)
            self.bodies = self.chart.render(self.cache, self.cache.get_rect(), self.when(), fix["lat"], fix["lon"],
                                            self.facing, self.lines)
            self.chart.hits = [(x + self.dome.x, y + self.dome.y, *r) for x, y, *r in self.chart.hits]
            self.dirty, self.drawn_at = False, now_s
            if self.tapped:                                   # keep the tapped object, at its new place
                key = self.hit_key(self.tapped)
                self.tapped = next((h for h in self.chart.hits if self.hit_key(h) == key), None)
        s.blit(self.cache, self.dome)
        s.fill(BG, self.panel.inflate(20, 28))
        self.draw_panel(fix, now_s)
        if self.tapped:
            pygame.draw.circle(s, WARN, self.tapped[:2], 16, 2)
        self.draw_bar(now_s)
        pygame.display.flip()

    @staticmethod
    def hit_key(h):
        return h[2], h[3], int(h[4]) if h[2] == "star" else None

    def draw_bar(self, now_s):
        s, f = self.screen, self.fonts
        pygame.draw.rect(s, PANEL, (0, 0, self.w, BAR_H))
        sun_up = self.bodies and self.bodies[0]["alt"] > 0
        draw_floating(s, 36, 6, 46, "sleepy" if sun_up else "happy", now_s, bob=2)
        s.blit(f["title"].render("Sky tonight", True, FG), (72, BAR_H // 2 - 14))
        for rect, label, _ in self.buttons:
            on = (label == "Now" and self.offset_h == 0) or (label == "Lines" and self.lines)
            pygame.draw.rect(s, (66, 96, 136) if on else (46, 52, 66), rect, border_radius=10)
            img = f["ui"].render(label, True, FG)
            s.blit(img, img.get_rect(center=rect.center))

    def text(self, x, y, msg, font="ui", colour=FG):
        img = self.fonts[font].render(msg, True, colour)
        self.screen.blit(img, (x, y))
        return y + img.get_height() + 4

    def info_for_day(self, t, fix):
        key = (t.astimezone().date(), round(fix["lat"], 1), round(fix["lon"], 1))
        if key not in self.day_info:
            day, lat, lon = key[0], fix["lat"], fix["lon"]
            info = {n: events.rise_set(n, day, lat, lon, h0=-0.833 if n in ("Sun", "Moon") else -0.5)
                    for n in ["Sun", "Moon"] + astro.PLANETS[:5]}
            info["night"] = events.night(t, lat, lon)
            self.day_info = {key: info}
        return self.day_info[key]

    def draw_panel(self, fix, now_s):
        t = self.when()
        x, y = self.panel.x, self.panel.y
        hh = events.hhmm
        stamp = t.strftime("%A %-d %B, %H:%M")
        rel = "now" if self.offset_h == 0 else f"{self.offset_h:+d} h from now"
        y = self.text(x, y, stamp, "big")
        src = {"gps": "GPS", "ip": "estimated from the internet"}.get(fix.get("source"), "last known place")
        where = fix.get("place") or f"{fix['lat']:.2f}°, {fix['lon']:.2f}°"
        y = self.text(x, y, f"{rel}  ·  {where} ({src})", "small", DIM) + 10
        info = self.info_for_day(t, fix)
        sr, ss = info["Sun"]
        y = self.text(x, y, f"Sun   rises {hh(sr)}   sets {hh(ss)}")
        dusk, dawn = info["night"]
        if dusk:
            y = self.text(x, y, f"Dark  from {hh(dusk)} to {hh(dawn)}", colour=DIM)
        frac, waxing, phase = astro.moon_phase(astro.day_number(t))
        draw_moon(self.screen, x + 14, y + 22, 13, frac, waxing)
        mr, ms = info["Moon"]
        self.text(x + 38, y + 2, f"{phase}, {frac * 100:.0f}% lit")
        y = self.text(x + 38, y + 26, f"rises {hh(mr)}   sets {hh(ms)}", "small", DIM) + 10
        y = self.text(x, y, "Planets", "planet", WARN)
        sun_alt = self.bodies[0]["alt"] if self.bodies else -90
        for b in self.bodies[2:7]:
            if b["alt"] > 0:
                note = f"{events.height(b['alt'])} in the {events.direction(b['az'])}"
                if sun_alt > -4:
                    note += " (sky too bright)" if b["name"] not in ("Venus", "Jupiter") or sun_alt > 2 else ""
                colour = FG
            else:
                r = info[b["name"]][0]
                note, colour = f"below the horizon{f' (rises {hh(r)})' if r else ''}", DIM
            y = self.text(x + 8, y, f"{b['name']}: {note}", "small", colour)
        y += 12
        box = pygame.Rect(x, y, self.panel.w, 112)
        pygame.draw.rect(self.screen, PANEL, box, border_radius=12)
        if self.tapped:
            lines = self.chart.describe(self.tapped)
            yy = self.text(x + 14, y + 10, lines[0], "planet", WARN)
            for line in lines[1:]:
                yy = self.text(x + 14, yy, line, "small")
        else:
            self.text(x + 14, y + 12, "Tap a star or planet to name it.", "small", DIM)
            self.text(x + 14, y + 38, "Drag round the circle to turn it: the direction", "small", DIM)
            self.text(x + 14, y + 60, "you face goes to the bottom.", "small", DIM)
        if sun_alt > -6 and dusk:
            self.text(x, box.bottom + 14, f"The stars come out about {hh(dusk)}.", "small", DIM)
        elif fix.get("source") == "default":
            self.text(x, box.bottom + 14, "Location unknown: showing Chicago. Connect Wi-Fi or plug in the GPS.",
                      "small", WARN)

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.draw(time.time())
            clock.tick(20 if self.drag else 6)
        self.locator.stop()
        return 0
