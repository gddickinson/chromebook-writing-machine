"""The map screen (pygame, full screen in cage).

Touch: drag to move, pinch to zoom, double-tap to zoom in. Mouse: drag, wheel. Keys: arrows move, + / - zoom,
Space = where am I, W = whole world, Esc closes. The map is drawn into a cached surface; while a finger moves
the cached picture is shifted or scaled, and redrawn sharply when the fingers lift.
"""
import math, time

import pygame

import mapdraw
import osm
from location import Locator
from pygame_ghost import draw_floating

BAR_H, FOOT_H = 60, 44
FG, DIM, PANEL, ACCENT, WARN = (220, 224, 232), (130, 138, 152), (30, 34, 44), (97, 175, 239), (229, 192, 123)


class MapScreen:
    def __init__(self, screen, locator=None):
        self.screen = screen
        self.w, self.h = screen.get_size()
        self.map_rect = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H - FOOT_H)
        self.view = mapdraw.View(self.map_rect.w, self.map_rect.h)
        self.layers = mapdraw.Layers()
        self.osm = osm.Tiles()                             # OpenStreetMap detail from the memory card, if there
        if self.osm.available:
            self.view.max_zoom = 17
        self.pending, self.drawn_at = False, 0.0
        f = "Inter,DejaVu Sans"
        self.fonts = {"country": pygame.font.SysFont(f, 17, bold=True), "city": pygame.font.SysFont(f, 15),
                      "ui": pygame.font.SysFont(f, 20), "title": pygame.font.SysFont(f, 24, bold=True),
                      "sea": pygame.font.SysFont(f, 16, italic=True), "state": pygame.font.SysFont(f, 14),
                      "region": pygame.font.SysFont(f, 15, italic=True), "peak": pygame.font.SysFont(f, 13)}
        self.locator = locator or Locator().start()
        self.cache, self.dirty = pygame.Surface(self.map_rect.size), True
        self.fingers, self.gesture = {}, None
        self.drag, self.last_tap, self.following = None, 0.0, True
        self.running = True
        y, h = 8, BAR_H - 16
        self.buttons = [(pygame.Rect(self.w - 100, y, 88, h), "Close", self.close),
                        (pygame.Rect(self.w - 200, y, 88, h), "World", self.world),
                        (pygame.Rect(self.w - 270, y, 58, h), "+", lambda: self.zoom(2)),
                        (pygame.Rect(self.w - 340, y, 58, h), "−", lambda: self.zoom(0.5)),
                        (pygame.Rect(self.w - 510, y, 158, h), "Where am I", self.where)]
        self.centred_once = False

    # --- actions ---------------------------------------------------------------------------------
    def close(self):
        self.running = False

    def world(self):
        self.view.scale, self.view.cx, self.view.cy = self.view.w, 0.5, 0.42
        self.view.clamp(); self.dirty = True; self.following = False

    def zoom(self, factor, at=None):
        self.view.zoom_at(factor, *(at or (self.view.w / 2, self.view.h / 2)))
        self.dirty = True

    def where(self):
        fix = self.locator.fix()
        if fix and fix.get("lat") is not None:
            self.view.cx, self.view.cy = mapdraw.lonlat_to_merc(fix["lon"], fix["lat"])
            if self.view.zoom < 5:
                self.view.scale = 256 * 2 ** (9 if fix.get("source") == "gps" else 6.5)
            self.view.clamp(); self.dirty = True; self.following = True

    # --- input ----------------------------------------------------------------------------------
    def local(self, x, y):
        return x - self.map_rect.x, y - self.map_rect.y

    def press(self, x, y):
        for rect, _, fn in self.buttons:
            if rect.collidepoint(x, y):
                fn(); return True
        return False

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            step = 0.25 / self.view.scale * self.view.w
            keys = {pygame.K_LEFT: (-step, 0), pygame.K_RIGHT: (step, 0), pygame.K_UP: (0, -step), pygame.K_DOWN: (0, step)}
            if e.key == pygame.K_ESCAPE:
                self.running = False
            elif e.key in keys:
                self.view.cx += keys[e.key][0]; self.view.cy += keys[e.key][1]
                self.view.clamp(); self.dirty = True; self.following = False
            elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self.zoom(2)
            elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.zoom(0.5)
            elif e.key == pygame.K_SPACE:
                self.where()
            elif e.key == pygame.K_w:
                self.world()
        elif e.type == pygame.FINGERDOWN:
            x, y = e.x * self.w, e.y * self.h
            if not self.fingers and self.press(x, y):
                return
            self.fingers[e.finger_id] = (x, y)
            self.start_gesture()
        elif e.type == pygame.FINGERMOTION and e.finger_id in self.fingers:
            self.fingers[e.finger_id] = (e.x * self.w, e.y * self.h)
        elif e.type == pygame.FINGERUP and e.finger_id in self.fingers:
            self.end_gesture(tap=self.gesture and len(self.fingers) == 1 and self.moved() < 12)
            del self.fingers[e.finger_id]
            self.start_gesture() if self.fingers else None
        elif e.type == pygame.MOUSEBUTTONDOWN and not getattr(e, "touch", False):
            if e.button == 1 and not self.press(*e.pos):
                self.fingers["mouse"] = e.pos; self.start_gesture()
            elif e.button in (4, 5):
                self.zoom(1.5 if e.button == 4 else 1 / 1.5, self.local(*e.pos))
        elif e.type == pygame.MOUSEMOTION and "mouse" in self.fingers and not getattr(e, "touch", False):
            self.fingers["mouse"] = e.pos
        elif e.type == pygame.MOUSEBUTTONUP and "mouse" in self.fingers and not getattr(e, "touch", False):
            self.end_gesture(tap=self.moved() < 6)
            del self.fingers["mouse"]

    def points(self):
        return [self.local(*p) for p in list(self.fingers.values())[:2]]

    def start_gesture(self):
        if self.gesture:
            self.apply_gesture()
        pts = self.points()
        self.gesture = {"start": pts, "view": (self.view.cx, self.view.cy, self.view.scale)}

    def moved(self):
        if not self.gesture:
            return 0
        a, b = self.gesture["start"][0], self.points()[0] if self.points() else self.gesture["start"][0]
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def transform(self):
        """(dx, dy, factor, centre) of the current gesture relative to its start."""
        s, now = self.gesture["start"], self.points()
        if len(s) >= 2 and len(now) >= 2:
            d0 = math.dist(s[0], s[1]) or 1
            factor = math.dist(now[0], now[1]) / d0
            c0 = ((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2)
            c1 = ((now[0][0] + now[1][0]) / 2, (now[0][1] + now[1][1]) / 2)
            return c1[0] - c0[0], c1[1] - c0[1], factor, c0
        if s and now:
            return now[0][0] - s[0][0], now[0][1] - s[0][1], 1.0, s[0]
        return 0, 0, 1.0, (0, 0)

    def apply_gesture(self):
        dx, dy, factor, c0 = self.transform()
        cx, cy, scale = self.gesture["view"]
        self.view.cx, self.view.cy, self.view.scale = cx, cy, scale
        if factor != 1.0:
            self.view.zoom_at(factor, *c0)
        self.view.cx -= dx / self.view.scale; self.view.cy -= dy / self.view.scale
        self.view.clamp()
        if dx or dy or factor != 1.0:
            self.dirty = True; self.following = False

    def end_gesture(self, tap=False):
        if not self.gesture:
            return
        self.apply_gesture()
        if tap:
            now = time.time()
            if now - self.last_tap < 0.35:
                self.zoom(2, self.gesture["start"][0]); now = 0
            self.last_tap = now
        self.gesture = None

    # --- drawing ---------------------------------------------------------------------------------
    def draw(self, now):
        s = self.screen
        if (self.pending and self.osm.changed and not self.gesture
                and (not self.osm.busy() or now - self.drawn_at > 1.0)):
            self.osm.changed = False                       # better tiles have arrived: draw again
            self.dirty = True
        if self.dirty and not self.gesture:
            self.pending = not mapdraw.render(self.cache, self.view, self.layers, self.fonts, self.osm)
            self.dirty, self.drawn_at = False, time.time()
        if self.gesture:                                   # live preview: shift / scale the cached picture
            dx, dy, factor, c0 = self.transform()
            img = self.cache if factor == 1.0 else pygame.transform.scale_by(self.cache, factor)
            pos = (self.map_rect.x + dx + c0[0] * (1 - factor), self.map_rect.y + dy + c0[1] * (1 - factor))
            s.fill(mapdraw.OCEAN, self.map_rect); s.blit(img, pos)
        else:
            s.blit(self.cache, self.map_rect)
            self.draw_me(now)
        self.draw_bars(now)
        pygame.display.flip()

    def draw_me(self, now):
        fix = self.locator.fix()
        if not fix or fix.get("lat") is None:
            return
        if not self.centred_once:
            self.centred_once = True
            self.where()
            return
        x, y = mapdraw.lonlat_to_merc(fix["lon"], fix["lat"])
        sx, sy = self.view.to_screen(x, y)
        sx, sy = sx + self.map_rect.x, sy + self.map_rect.y
        if not self.map_rect.collidepoint(sx, sy):
            return
        if fix["source"] == "ip":                            # approximate: a soft circle ~25 km across
            r = max(14, int(25000 / (40075000 * math.cos(math.radians(fix["lat"]))) * self.view.scale))
            area = pygame.Rect(int(sx) - r, int(sy) - r, 2 * r, 2 * r).clip(self.map_rect)
            if area.w and area.h:                            # only the part on screen (close in it is huge)
                ring = pygame.Surface(area.size, pygame.SRCALPHA)
                c = (int(sx) - area.x, int(sy) - area.y)
                if r < self.map_rect.w // 2:                 # no tint once it is bigger than the screen
                    pygame.draw.circle(ring, (*WARN, 50), c, r)
                pygame.draw.circle(ring, (*WARN, 160), c, r, 2)
                self.screen.blit(ring, area)
        else:
            pulse = 10 + 6 * (1 + math.sin(now * 3))
            pygame.draw.circle(self.screen, ACCENT, (int(sx), int(sy)), int(pulse), 2)
            pygame.draw.circle(self.screen, ACCENT, (int(sx), int(sy)), 6)
        draw_floating(self.screen, sx, sy - 62, 46, "happy" if fix["source"] == "gps" else "calm", now, bob=3)

    def draw_bars(self, now):
        s, f = self.screen, self.fonts
        pygame.draw.rect(s, PANEL, (0, 0, self.w, BAR_H))
        draw_floating(s, 36, 6, 46, "happy", now, bob=2)
        s.blit(f["title"].render("World map", True, FG), (72, BAR_H // 2 - 14))
        for rect, label, _ in self.buttons:
            pygame.draw.rect(s, (46, 52, 66), rect, border_radius=10)
            img = f["ui"].render(label, True, FG)
            s.blit(img, img.get_rect(center=rect.center))
        foot = pygame.Rect(0, self.h - FOOT_H, self.w, FOOT_H)
        pygame.draw.rect(s, PANEL, foot)
        text, colour = self.status()
        s.blit(f["ui"].render(text, True, colour), (16, foot.y + 10))
        self.draw_scale(foot)

    def status(self):
        fix = self.locator.fix()
        if not fix:
            return "Finding where we are… (plug in the GPS, or connect to Wi-Fi)", DIM
        pos = ""
        if fix.get("lat") is not None:
            pos = f"{abs(fix['lat']):.4f}°{'N' if fix['lat'] >= 0 else 'S'}  {abs(fix['lon']):.4f}°{'E' if fix['lon'] >= 0 else 'W'}"
        if fix["source"] == "gps":
            extra = f"   {fix.get('sats', '?')} satellites"
            if fix.get("speed_kmh", 0) > 2:
                extra += f"   {fix['speed_kmh']:.0f} km/h"
            if fix.get("alt") is not None:
                extra += f"   {fix['alt']:.0f} m up"
            return f"GPS  {pos}{extra}", ACCENT
        if fix.get("gps_waiting"):
            return f"GPS found, waiting for satellites ({fix.get('sats', 0)} so far). Go near a window.  {pos}", WARN
        return f"Approximate, from the internet: {fix.get('place', '')}   {pos}", WARN

    def draw_scale(self, foot):
        lat = mapdraw.merc_to_lat(self.view.cy)
        m_per_px = 40075016 * math.cos(math.radians(lat)) / self.view.scale
        target = m_per_px * 140
        nice = 10 ** math.floor(math.log10(target))
        for k in (5, 2, 1):
            if k * nice <= target:
                nice *= k; break
        px = nice / m_per_px
        x1, y = self.w - 24, foot.y + FOOT_H // 2 + 6
        pygame.draw.line(self.screen, FG, (x1 - px, y), (x1, y), 2)
        for x in (x1 - px, x1):
            pygame.draw.line(self.screen, FG, (x, y - 6), (x, y), 2)
        label = f"{nice / 1000:g} km" if nice >= 1000 else f"{nice:g} m"
        img = self.fonts["ui"].render(label, True, FG)
        self.screen.blit(img, (x1 - px - img.get_width() - 10, y - 16))

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.draw(time.time())
            clock.tick(30 if self.gesture else 12)
        self.locator.stop()
        return 0
