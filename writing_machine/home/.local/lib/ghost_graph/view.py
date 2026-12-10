"""The graph window: which part of the plane is shown in which screen rectangle, and the grid and axes.

View(rect, xmin, xmax, ymin, ymax): sx(x)/sy(y) world -> screen (numbers or numpy arrays), wx(px)/wy(py) back.
pan(dx, dy) in pixels; zoom(factor, px, py) about a screen point (factor > 1 zooms in); square() makes one unit the
same length on both axes; standard() is -10..10 like a calculator's ZStandard.
draw_grid(screen, view, fonts) draws minor and major grid lines, the axes and the numbers along them.
"""
import math

import pygame

GRID_MINOR, GRID_MAJOR, AXIS, LABEL = (30, 34, 42), (44, 50, 62), (130, 138, 152), (150, 158, 172)
PLOT_BG = (18, 20, 25)


def nice_step(span, pixels, target_px=90):
    """A 1-2-5 step so that grid lines are about target_px apart."""
    raw = span / max(1.0, pixels / target_px)
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 5, 10):
        if m * mag >= raw:
            return m * mag
    return 10 * mag


def label(v, step):
    if v == 0:
        return "0"
    if abs(v) >= 1e5 or (abs(v) < 1e-3):
        return f"{v:.2g}".replace("e+0", "e").replace("e-0", "e-")
    decimals = max(0, -int(math.floor(math.log10(step)))) if step < 1 else 0
    return f"{v:.{decimals}f}"


class View:
    def __init__(self, rect, xmin=-10.0, xmax=10.0, ymin=-10.0, ymax=10.0):
        self.rect = pygame.Rect(rect)
        self.set(xmin, xmax, ymin, ymax)

    def set(self, xmin, xmax, ymin, ymax):
        if not (math.isfinite(xmin) and math.isfinite(xmax) and xmax - xmin > 1e-12):
            xmin, xmax = -10.0, 10.0
        if not (math.isfinite(ymin) and math.isfinite(ymax) and ymax - ymin > 1e-12):
            ymin, ymax = -10.0, 10.0
        self.xmin, self.xmax, self.ymin, self.ymax = float(xmin), float(xmax), float(ymin), float(ymax)

    def bounds(self):
        return [self.xmin, self.xmax, self.ymin, self.ymax]

    # world <-> screen
    def sx(self, x):
        return self.rect.x + (x - self.xmin) / (self.xmax - self.xmin) * self.rect.w

    def sy(self, y):
        return self.rect.bottom - (y - self.ymin) / (self.ymax - self.ymin) * self.rect.h

    def wx(self, px):
        return self.xmin + (px - self.rect.x) / self.rect.w * (self.xmax - self.xmin)

    def wy(self, py):
        return self.ymin + (self.rect.bottom - py) / self.rect.h * (self.ymax - self.ymin)

    def per_px(self):
        return (self.xmax - self.xmin) / self.rect.w, (self.ymax - self.ymin) / self.rect.h

    # moving
    def pan(self, dx, dy):
        ux, uy = self.per_px()
        self.set(self.xmin - dx * ux, self.xmax - dx * ux, self.ymin + dy * uy, self.ymax + dy * uy)

    def zoom(self, factor, px=None, py=None, axis="both"):
        px = self.rect.centerx if px is None else px
        py = self.rect.centery if py is None else py
        cx, cy = self.wx(px), self.wy(py)
        fx = factor if axis in ("both", "x") else 1.0
        fy = factor if axis in ("both", "y") else 1.0
        xmin, xmax = cx - (cx - self.xmin) / fx, cx + (self.xmax - cx) / fx
        ymin, ymax = cy - (cy - self.ymin) / fy, cy + (self.ymax - cy) / fy
        if 1e-9 < xmax - xmin < 1e9 and 1e-9 < ymax - ymin < 1e9:
            self.set(xmin, xmax, ymin, ymax)

    def square(self):
        """Keep the x range; make the y range match so circles look round."""
        ux, _ = self.per_px()
        cy, half = (self.ymin + self.ymax) / 2, ux * self.rect.h / 2
        self.set(self.xmin, self.xmax, cy - half, cy + half)

    def standard(self):
        self.set(-10, 10, -10, 10)

    def standard_square(self):
        self.set(-10, 10, -10, 10)
        self.square()


def draw_grid(screen, view, font):
    r = view.rect
    pygame.draw.rect(screen, PLOT_BG, r)
    sx, sy = nice_step(view.xmax - view.xmin, r.w), nice_step(view.ymax - view.ymin, r.h)
    for step, colour in ((sx / 5, GRID_MINOR), (sx, GRID_MAJOR)):
        if step / (view.xmax - view.xmin) * r.w < 8:
            continue
        k = math.ceil(view.xmin / step)
        while k * step <= view.xmax:
            px = round(view.sx(k * step))
            pygame.draw.line(screen, colour, (px, r.y), (px, r.bottom - 1))
            k += 1
    for step, colour in ((sy / 5, GRID_MINOR), (sy, GRID_MAJOR)):
        if step / (view.ymax - view.ymin) * r.h < 8:
            continue
        k = math.ceil(view.ymin / step)
        while k * step <= view.ymax:
            py = round(view.sy(k * step))
            pygame.draw.line(screen, colour, (r.x, py), (r.right - 1, py))
            k += 1
    # axes (or the edge they would be beyond), and the numbers
    ax = min(max(round(view.sy(0)), r.y), r.bottom - 1)
    ay = min(max(round(view.sx(0)), r.x), r.right - 1)
    if view.ymin <= 0 <= view.ymax:
        pygame.draw.line(screen, AXIS, (r.x, ax), (r.right - 1, ax), 2)
    if view.xmin <= 0 <= view.xmax:
        pygame.draw.line(screen, AXIS, (ay, r.y), (ay, r.bottom - 1), 2)
    k = math.ceil(view.xmin / sx)
    while k * sx <= view.xmax:
        v = k * sx
        if abs(v) > sx / 2:
            img = font.render(label(v, sx), True, LABEL)
            px = round(view.sx(v))
            ty = ax + 4 if ax + 4 + img.get_height() < r.bottom else ax - 4 - img.get_height()
            if r.x + 2 < px - img.get_width() / 2 and px + img.get_width() / 2 < r.right - 2:
                screen.blit(img, (px - img.get_width() / 2, ty))
        k += 1
    k = math.ceil(view.ymin / sy)
    while k * sy <= view.ymax:
        v = k * sy
        if abs(v) > sy / 2:
            img = font.render(label(v, sy), True, LABEL)
            py = round(view.sy(v))
            tx = ay - 6 - img.get_width() if ay - 6 - img.get_width() > r.x else ay + 6
            if r.y + 2 < py - img.get_height() / 2 and py + img.get_height() / 2 < r.bottom - 2:
                screen.blit(img, (tx, py - img.get_height() / 2))
        k += 1
