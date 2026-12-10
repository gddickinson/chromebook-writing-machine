"""Drawing the sky dome: the whole sky above you as a circle (zenith in the middle, horizon round the edge),
the direction you face at the bottom, east and west swapped as when you hold a star chart over your head.

`SkyChart.render(surface, rect, t, lat, lon, facing, show)` draws and remembers where each object landed (`hits`),
so a tap can be answered. Stars and the Milky Way come from ~/.local/share/ghost_sky/sky.npz (build_data.py).
"""
import math
import os

import numpy as np
import pygame

import astro
import events

DATA = os.path.expanduser("~/.local/share/ghost_sky/sky.npz")
BG = (22, 24, 29)
LINES, CON_LABEL, STAR_LABEL = (64, 84, 122), (112, 128, 160), (196, 204, 220)
PLANET_COL = {"Mercury": (200, 190, 175), "Venus": (255, 248, 220), "Mars": (240, 130, 90), "Jupiter": (240, 220, 180),
              "Saturn": (230, 210, 150), "Uranus": (170, 220, 230), "Neptune": (140, 170, 240)}
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def sky_colour(sun_alt):
    """Background of the dome from the Sun's height: day, twilight, night."""
    stops = [(-18, (8, 10, 22)), (-12, (12, 16, 36)), (-6, (26, 36, 72)), (0, (56, 80, 130)), (10, (78, 120, 180))]
    if sun_alt <= stops[0][0]:
        return stops[0][1]
    for (a0, c0), (a1, c1) in zip(stops, stops[1:]):
        if sun_alt <= a1:
            k = (sun_alt - a0) / (a1 - a0)
            return tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))
    return stops[-1][1]


def star_colour(bv):
    """B-V colour index -> a gentle tint (blue-white to orange)."""
    bv = np.clip(bv, -0.3, 1.8)
    r = np.clip(200 + 40 * bv, 170, 255); g = np.clip(220 - 25 * np.abs(bv - 0.4), 170, 235)
    b = np.clip(255 - 70 * bv, 140, 255)
    return np.stack([r, g, b], 1).astype(int)


def mag_limit(sun_alt):
    return 5.6 if sun_alt < -15 else 4.5 if sun_alt < -10 else 3.0 if sun_alt < -6 else 1.5 if sun_alt < -2 else -1.0


class SkyChart:
    def __init__(self, fonts):
        d = np.load(DATA)
        self.d = {k: d[k] for k in d.files}
        self.fonts = fonts
        self.cnames = dict(zip(self.d["cdesig"], self.d["cname"]))
        self.hits = []
        self._prec_day = None

    def _precessed(self, day):
        """Star, line, label and Milky Way coordinates moved to the current equinox (once a day)."""
        if self._prec_day == round(day):
            return
        self._prec_day = round(day)
        d = self.d

        def p(ra, dec):
            r, de = astro.precess(np.radians(ra), np.radians(dec), day)
            return np.degrees(r), np.degrees(de)
        self.stars = p(d["ra"], d["dec"])
        self.seg1, self.seg2 = p(d["segs"][:, 0], d["segs"][:, 1]), p(d["segs"][:, 2], d["segs"][:, 3])
        self.cons = p(d["cra"], d["cdec"])
        self.mw = p(d["mw_pts"][:, 0], d["mw_pts"][:, 1])

    def project(self, alt, az):
        """alt/az (degrees, arrays) -> screen x, y; the horizon is the circle's edge (stereographic)."""
        r = self.R * np.tan(np.radians(np.clip(90 - alt, 0, 170)) / 2)
        th = np.radians(az - self.facing)
        return self.cx + r * np.sin(th), self.cy + r * np.cos(th)

    def _altaz(self, radec):
        alt, az = astro.altaz(radec[0], radec[1], self.lat, self.lst)
        return astro.refract(alt), az

    def render(self, surf, rect, t, lat, lon, facing, show_lines=True):
        self.lat, self.facing, self.when = lat, facing, t
        self.cx, self.cy, self.R = rect.centerx, rect.centery, rect.h // 2 - 34
        day = astro.day_number(t)
        self.lst = astro.lst(t, lon)
        self._precessed(day)
        bodies = events.bodies(t, lat, lon)
        sun_alt = bodies[0]["alt"]
        self.hits, self.labels = [], []
        dome = pygame.Surface(rect.size)
        dome.fill(BG)
        ox, oy = rect.x, rect.y
        self.cx -= ox; self.cy -= oy
        base = sky_colour(sun_alt)
        for k in range(40, 0, -1):                                   # a little brighter towards the horizon
            c = tuple(min(255, int(v * (1 + 0.3 * (k / 40) ** 2))) for v in base)
            pygame.draw.circle(dome, c, (self.cx, self.cy), int(self.R * (0.4 + 0.6 * k / 40)) + 1)
        pygame.draw.circle(dome, base, (self.cx, self.cy), int(self.R * 0.4))
        grid = tuple(min(255, int(v * 1.25) + 14) for v in base)
        if sun_alt < -10:
            self._milky_way(dome, sun_alt)
        for a in (30, 60):
            pygame.draw.circle(dome, grid, (self.cx, self.cy), int(self.R * math.tan(math.radians(90 - a) / 2)), 1)
        if show_lines and sun_alt < -6:
            self._lines(dome)
        self._stars(dome, sun_alt)
        if show_lines and sun_alt < -6:
            self._con_labels(dome)
        self._bodies(dome, bodies, day, mag_limit(sun_alt) + 0.5)
        self._place_labels(dome)
        mask = pygame.Surface(rect.size, pygame.SRCALPHA)               # hide everything below the horizon
        mask.fill((*BG, 255))
        pygame.draw.circle(mask, (0, 0, 0, 0), (self.cx, self.cy), self.R)
        dome.blit(mask, (0, 0))
        pygame.draw.circle(dome, (90, 104, 132), (self.cx, self.cy), self.R, 2)
        self._compass(dome)
        surf.blit(dome, rect)
        self.hits = [(x + ox, y + oy, *rest) for x, y, *rest in self.hits]
        self.cx += ox; self.cy += oy
        return bodies

    def _milky_way(self, dome, sun_alt):
        alt, az = self._altaz(self.mw)
        x, y = self.project(alt, az)
        layer = pygame.Surface(dome.get_size(), pygame.SRCALPHA)
        ring, level = self.d["mw_ring"], self.d["mw_level"]
        strength = 1.0 if sun_alt < -15 else 0.5
        for k in range(len(level)):
            a, b = ring[k], ring[k + 1]
            if (alt[a:b] > -10).any():
                pts = np.stack([x[a:b], y[a:b]], 1)
                pygame.draw.polygon(layer, (150, 165, 210, int(9 * strength * level[k])), pts.tolist())
        dome.blit(layer, (0, 0))

    def _lines(self, dome):
        a1, z1 = self._altaz(self.seg1)
        a2, z2 = self._altaz(self.seg2)
        keep = (a1 > -3) | (a2 > -3)
        x1, y1 = self.project(a1[keep], z1[keep]); x2, y2 = self.project(a2[keep], z2[keep])
        for p, q, r, s in zip(x1, y1, x2, y2):
            pygame.draw.aaline(dome, LINES, (p, q), (r, s))

    def _stars(self, dome, sun_alt):
        d = self.d
        alt, az = self._altaz(self.stars)
        keep = (alt > 0) & (d["mag"] < mag_limit(sun_alt))
        idx = np.nonzero(keep)[0]
        x, y = self.project(alt[idx], az[idx])
        cols = star_colour(d["bv"][idx])
        mags = d["mag"][idx]
        sizes = np.clip(4.6 - 0.8 * mags, 1, 6)
        for k in np.argsort(-mags):                                   # faint first, bright on top
            px, py, s = int(x[k]), int(y[k]), sizes[k]
            col = tuple(cols[k]) if mags[k] < 4 else tuple(int(c * 0.75) for c in cols[k])
            if s > 2.5:
                glow = pygame.Surface((int(s * 6), int(s * 6)), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*col, 40), (int(s * 3), int(s * 3)), int(s * 2.6))
                dome.blit(glow, (px - int(s * 3), py - int(s * 3)))
            if s <= 1.3:
                dome.set_at((px, py), col)
            else:
                pygame.draw.circle(dome, col, (px, py), max(1, round(s / 1.5)))
            i = idx[k]
            if mags[k] < 4.5:
                self.hits.append((px, py, "star", str(d["label"][i]), i, float(alt[i]), float(az[i])))
        seen = set()
        for k in np.argsort(mags):
            name = str(d["label"][idx[k]])
            if name and alt[idx[k]] > 3 and name not in seen:
                seen.add(name)
                self.labels.append((2, self.fonts["star"].render(name, True, STAR_LABEL), int(x[k]), int(y[k]), False))

    def _con_labels(self, dome):
        alt, az = self._altaz(self.cons)
        rank = self.d["crank"]
        for i in np.nonzero((alt > 8) & (rank <= 2))[0]:
            x, y = self.project(alt[i], az[i])
            img = self.fonts["con"].render(str(self.d["cname"][i]).upper(), True, CON_LABEL)
            self.labels.append((3, img, int(x), int(y), True))

    def _bodies(self, dome, bodies, day, faintest):
        f = self.fonts["planet"]
        for b in bodies[::-1]:                                        # Sun and Moon drawn last (on top)
            alt = float(astro.refract(b["alt"]))
            if alt < -1 or b["mag"] > faintest:
                continue
            x, y = (int(v) for v in self.project(alt, b["az"]))
            name = b["name"]
            if name == "Sun":
                for r, a in ((34, 30), (24, 60)):
                    g = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
                    pygame.draw.circle(g, (255, 230, 150, a), (r, r), r); dome.blit(g, (x - r, y - r))
                pygame.draw.circle(dome, (255, 236, 170), (x, y), 14)
            elif name == "Moon":
                draw_moon(dome, x, y, 15, *astro.moon_phase(day)[:2])
            else:
                col = PLANET_COL[name]
                r = int(np.clip(5 - 0.9 * b["mag"], 3, 9))
                g = pygame.Surface((6 * r, 6 * r), pygame.SRCALPHA)
                pygame.draw.circle(g, (*col, 50), (3 * r, 3 * r), 2 * r); dome.blit(g, (x - 3 * r, y - 3 * r))
                pygame.draw.circle(dome, col, (x, y), r)
            img = f.render(name, True, PLANET_COL.get(name, (255, 240, 200)))
            self.labels.append((0 if name in ("Sun", "Moon") else 1, img, x, y, False))
            self.hits.append((x, y, "body", name, b, b["alt"], b["az"]))

    def _place_labels(self, dome):
        """Planets first, then star names, then constellation names; a label that would overlap is moved
        to another side of its object, or left out."""
        placed = []
        for _, img, x, y, centred in sorted(self.labels, key=lambda l: l[0]):
            w, h = img.get_size()
            spots = [(x - w // 2, y - h // 2)] if centred else \
                [(x + 8, y - h + 2), (x + 8, y - 2), (x - w - 8, y - h + 2), (x - w - 8, y - 2), (x - w // 2, y + 8)]
            for sx, sy in spots:
                r = pygame.Rect(sx, sy, w, h)
                inside = all((px - self.cx) ** 2 + (py - self.cy) ** 2 < self.R ** 2
                             for px, py in (r.topleft, r.topright, r.bottomleft, r.bottomright))
                if inside and r.collidelist(placed) < 0:
                    placed.append(r.inflate(4, 0))
                    dome.blit(img, r)
                    break

    def _compass(self, dome):
        f = self.fonts["compass"]
        for k, label in enumerate(COMPASS):
            x, y = self.project(np.array(-4.0), np.array(k * 45.0))
            img = f.render(label, True, (229, 192, 123) if len(label) == 1 else (150, 158, 176))
            dome.blit(img, img.get_rect(center=(int(x), int(y))))

    def nearest(self, x, y, radius=28):
        best, bd = None, radius ** 2
        for h in self.hits:
            dd = (h[0] - x) ** 2 + (h[1] - y) ** 2 - (300 if h[2] == "body" else 0)
            if dd < bd:
                best, bd = h, dd
        return best

    def describe(self, hit):
        """Lines of text about a tapped object."""
        _, _, kind, name, ref, alt, az = hit
        where = f"{alt:.0f}° up in the {events.direction(az)}"
        if kind == "star":
            d = self.d
            con = self.cnames.get(str(d["con"][ref]), "")
            title = name or (f"A star in {con}" if con else "A star")
            return [title, f"Star, magnitude {d['mag'][ref]:.1f}" + (f", in {con}" if con and name else ""), where]
        if name == "Moon":
            frac, _, phase = astro.moon_phase(astro.day_number(self.when))
            return ["The Moon", f"{phase}, {frac * 100:.0f}% lit", where]
        if name == "Sun":
            return ["The Sun", "Never look straight at it", where]
        return [name, f"Planet, magnitude {ref['mag']:.1f}", where]


def draw_moon(surf, x, y, r, frac, waxing):
    """The Moon with its lit part: a disc, then the terminator as an ellipse."""
    dark, lit = (50, 54, 66), (236, 232, 214)
    pygame.draw.circle(surf, dark, (x, y), r)
    m = pygame.Surface((2 * r + 2, 2 * r + 2), pygame.SRCALPHA)
    k = 1 - 2 * frac                                              # +1 new ... -1 full: terminator ellipse width
    for row in range(-r, r + 1):
        half = math.sqrt(max(0, r * r - row * row))
        edge = half * k
        a, b = (edge, half) if waxing else (-half, -edge)           # waxing: lit on the right (northern view)
        if b > a:
            pygame.draw.line(m, lit, (r + 1 + a, r + 1 + row), (r + 1 + b, r + 1 + row))
    surf.blit(m, (x - r - 1, y - r - 1))
