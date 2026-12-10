"""Shared look for TI-84 Link (the ghost theme): colours, fonts, buttons, text, the calculator's LCD."""
import pygame

BAR_H = 64
BG, PANEL, BTN, FG, DIM = (22, 24, 29), (30, 34, 44), (46, 52, 66), (220, 224, 232), (130, 138, 152)
ACCENT, GOOD, WARN, BAD = (97, 175, 239), (152, 195, 121), (229, 192, 123), (224, 108, 117)
LCD_BG, LCD_INK = (178, 190, 168), (28, 34, 40)


class Fonts:
    def __init__(self):
        f = "Inter,DejaVu Sans"
        self.ui, self.small = pygame.font.SysFont(f, 20), pygame.font.SysFont(f, 16)
        self.tiny = pygame.font.SysFont(f, 13)
        self.title, self.big = pygame.font.SysFont(f, 24, bold=True), pygame.font.SysFont(f, 30, bold=True)
        self.mono = pygame.font.SysFont("DejaVu Sans Mono", 20)
        self.mono_small = pygame.font.SysFont("DejaVu Sans Mono", 16)


def text(screen, s, font, colour, **pos):
    img = font.render(s, True, colour)
    rect = img.get_rect(**pos)
    screen.blit(img, rect)
    return rect


def button(screen, fonts, rect, label, colour=BTN, text_colour=FG, enabled=True, font=None):
    pygame.draw.rect(screen, colour if enabled else (36, 40, 50), rect, border_radius=10)
    img = (font or fonts.ui).render(label, True, text_colour if enabled else DIM)
    screen.blit(img, img.get_rect(center=rect.center))


def wrap(font, s, width):
    lines = []
    for para in s.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = (line + " " + word) if line else word
            if font.size(trial)[0] > width and line:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
    return lines


def lcd_surface(pixels, scale):
    """64x96 array of 0/1 -> a Surface scale times bigger, in LCD colours."""
    import numpy as np
    h, w = pixels.shape
    rgb = np.where(pixels[..., None] > 0, np.array(LCD_INK, np.uint8), np.array(LCD_BG, np.uint8))
    surf = pygame.surfarray.make_surface(np.ascontiguousarray(rgb.transpose(1, 0, 2)))
    return pygame.transform.scale(surf, (w * scale, h * scale))


class Bar:
    """Top bar: ghost, title, then buttons from the right. buttons = [(label, callback)]."""

    def __init__(self, screen, fonts, title, buttons):
        self.screen, self.fonts, self.title = screen, fonts, title
        self.set(buttons)

    def set(self, buttons, selected=None):
        x, self.hits, self.selected = self.screen.get_width() - 12, [], selected
        for label, fn in reversed(buttons):
            w = self.fonts.ui.size(label)[0] + 36
            x -= w
            self.hits.append((pygame.Rect(x, 10, w, BAR_H - 20), label, fn))
            x -= 10

    def draw(self, now, mood="happy"):
        from pygame_ghost import draw_floating
        s = self.screen
        pygame.draw.rect(s, (28, 31, 38), (0, 0, s.get_width(), BAR_H))
        draw_floating(s, 36, 8, 46, mood, now, bob=2)
        text(s, self.title, self.fonts.title, FG, midleft=(70, BAR_H // 2))
        for rect, label, _ in self.hits:
            on = label == self.selected
            button(s, self.fonts, rect, label, ACCENT if on else PANEL, BG if on else FG)

    def tap(self, x, y):
        for rect, label, fn in self.hits:
            if rect.collidepoint(x, y):
                fn()
                return True
        return False
