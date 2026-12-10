"""Ghost Graph's widgets, on top of TI-84 Link's ghost theme (colours, Fonts, button, text, wrap, Bar).

TextField: one line of editable text with a cursor (insert, backspace, delete, arrows, Home/End) and draw().
Slider: a parameter's track; drag to set; ▶ animates it back and forth between its ends.
Toast: a short message near the top of the screen.
"""
import os
import sys

import pygame

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ti84link"))
from theme import ACCENT, BAD, BAR_H, BG, BTN, DIM, FG, GOOD, PANEL, WARN, Bar, Fonts, button, text, wrap  # noqa

__all__ = ["ACCENT", "BAD", "BAR_H", "BG", "BTN", "DIM", "FG", "GOOD", "PANEL", "WARN", "Bar", "Fonts", "button",
           "text", "wrap", "TextField", "Slider", "Toast", "fit_text"]


def fit_text(font, s, width):
    """Shorten with … at the end so it fits."""
    if font.size(s)[0] <= width:
        return s
    while s and font.size(s + "…")[0] > width:
        s = s[:-1]
    return s + "…"


class TextField:
    def __init__(self, value=""):
        self.value, self.cursor = value, len(value)

    def set(self, value):
        self.value, self.cursor = value, len(value)

    def insert(self, s):
        self.value = self.value[:self.cursor] + s + self.value[self.cursor:]
        self.cursor += len(s)
        if s in ("()", "{}", "||"):
            self.cursor -= 1                      # pairs land with the cursor inside

    def key(self, k):
        """Editing keys; True if handled."""
        if k == pygame.K_BACKSPACE and self.cursor:
            self.value = self.value[:self.cursor - 1] + self.value[self.cursor:]
            self.cursor -= 1
        elif k == pygame.K_DELETE:
            self.value = self.value[:self.cursor] + self.value[self.cursor + 1:]
        elif k == pygame.K_LEFT:
            self.cursor = max(0, self.cursor - 1)
        elif k == pygame.K_RIGHT:
            self.cursor = min(len(self.value), self.cursor + 1)
        elif k == pygame.K_HOME:
            self.cursor = 0
        elif k == pygame.K_END:
            self.cursor = len(self.value)
        else:
            return k == pygame.K_BACKSPACE
        return True

    def click(self, font, x_offset):
        """Put the cursor at a pixel offset into the text."""
        best, best_d = 0, abs(x_offset)
        for i in range(1, len(self.value) + 1):
            d = abs(font.size(self.value[:i])[0] - x_offset)
            if d < best_d:
                best, best_d = i, d
        self.cursor = best

    def draw(self, screen, font, rect, colour, focused, now, placeholder=""):
        shown = self.value or placeholder
        img = font.render(shown, True, colour if self.value else DIM)
        cx = font.size(self.value[:self.cursor])[0]
        shift = max(0, cx - rect.w + 12)                  # keep the cursor in view
        clip = screen.get_clip()
        screen.set_clip(rect)
        screen.blit(img, (rect.x - shift, rect.centery - img.get_height() // 2))
        if focused and int(now * 2) % 2 == 0:
            x = rect.x - shift + cx
            pygame.draw.line(screen, ACCENT, (x, rect.centery - 13), (x, rect.centery + 13), 2)
        screen.set_clip(clip)


class Slider:
    """Draws a slider for graph.sliders[name]; the panel passes events."""

    def __init__(self, name):
        self.name, self.playing, self.direction = name, False, 1

    @staticmethod
    def track(rect):
        return pygame.Rect(rect.x + 120, rect.centery - 3, rect.w - 190, 6)

    @staticmethod
    def play_rect(rect):
        return pygame.Rect(rect.right - 56, rect.y + 4, 48, rect.h - 8)

    def value_at(self, s, rect, px):
        t = self.track(rect)
        f = min(1.0, max(0.0, (px - t.x) / t.w))
        v = s["min"] + f * (s["max"] - s["min"])
        step = (s["max"] - s["min"]) / 200
        return round(round(v / step) * step, 10) if step else v

    def tick(self, s, dt):
        """Animate: about 6 seconds end to end."""
        if not self.playing:
            return None
        span = s["max"] - s["min"]
        v = s["value"] + self.direction * span * dt / 6
        if v >= s["max"] or v <= s["min"]:
            self.direction *= -1
            v = min(s["max"], max(s["min"], v))
        return v

    def draw(self, screen, fonts, rect, s, colour):
        text(screen, f"{self.name} = {s['value']:.4g}", fonts.ui, FG, midleft=(rect.x + 8, rect.centery))
        t = self.track(rect)
        pygame.draw.rect(screen, BTN, t, border_radius=3)
        f = (s["value"] - s["min"]) / ((s["max"] - s["min"]) or 1)
        knob = (t.x + max(0.0, min(1.0, f)) * t.w, t.centery)
        pygame.draw.rect(screen, colour, (t.x, t.y, knob[0] - t.x, t.h), border_radius=3)
        pygame.draw.circle(screen, FG, knob, 11)
        pygame.draw.circle(screen, colour, knob, 8)
        text(screen, f"{s['min']:g}", fonts.tiny, DIM, midtop=(t.x, t.bottom + 7))
        text(screen, f"{s['max']:g}", fonts.tiny, DIM, midtop=(t.right, t.bottom + 7))
        pr = self.play_rect(rect)
        button(screen, fonts, pr, "", ACCENT if self.playing else BTN)
        cx, cy = pr.center
        if self.playing:                                   # stop: a square
            pygame.draw.rect(screen, BG, (cx - 7, cy - 7, 14, 14), border_radius=2)
        else:                                              # play: a triangle
            pygame.draw.polygon(screen, FG, [(cx - 6, cy - 9), (cx - 6, cy + 9), (cx + 9, cy)])


class Toast:
    def __init__(self):
        self.msg, self.until, self.colour = "", 0.0, FG

    def show(self, msg, now, seconds=4.0, colour=FG):
        self.msg, self.until, self.colour = msg, now + seconds, colour

    def draw(self, screen, fonts, now):
        if now > self.until or not self.msg:
            return
        w, h = screen.get_size()
        lines = wrap(fonts.ui, self.msg, 760)
        box = pygame.Rect(0, 0, max(fonts.ui.size(l)[0] for l in lines) + 48, 26 * len(lines) + 28)
        box.midtop = (w // 2, BAR_H + 12)
        pygame.draw.rect(screen, (40, 46, 60), box, border_radius=14)
        pygame.draw.rect(screen, self.colour, box, 2, border_radius=14)
        for i, l in enumerate(lines):
            text(screen, l, fonts.ui, FG, midtop=(box.centerx, box.y + 14 + 26 * i))
