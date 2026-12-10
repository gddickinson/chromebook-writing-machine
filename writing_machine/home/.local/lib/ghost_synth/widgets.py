"""Shared look and touch widgets for Ghost Synth screens: colours, Button, text, and Picker (a pop-up list)."""
import pygame

BG, PANEL, FG, DIM, ACCENT = (20, 22, 28), (36, 40, 50), (220, 224, 232), (110, 116, 130), (97, 175, 239)
WARM, GREEN, RED = (229, 192, 123), (152, 195, 121), (224, 108, 117)


class Button:
    def __init__(self, label, rect, action, group=None):
        self.label, self.rect, self.action, self.group = label, pygame.Rect(rect), action, group


class Fonts:
    def __init__(self):
        self.font = pygame.font.SysFont("Inter,DejaVu Sans", 22)
        self.big = pygame.font.SysFont("Inter,DejaVu Sans", 30, bold=True)
        self.small = pygame.font.SysFont("Inter,DejaVu Sans", 16)


def text(screen, s, pos, font, colour=FG, centre=False):
    img = font.render(s, True, colour)
    r = img.get_rect(center=pos) if centre else img.get_rect(topleft=pos)
    screen.blit(img, r)


def button(screen, fonts, b, label=None, active=False, colour=None):
    pygame.draw.rect(screen, colour or (ACCENT if active else PANEL), b.rect, border_radius=10)
    s = label if label is not None else b.label
    font = fonts.font
    while font.size(s)[0] > b.rect.w - 12 and len(s) > 4:
        s = s.rstrip("…")[:-1] + "…"
    text(screen, s, b.rect.center, font, BG if active or colour else FG, centre=True)


class Picker:
    """A pop-up grid of choices over the screen. choose(label) is called with the chosen label."""

    def __init__(self, title, labels, choose, screen_size, columns=4, active=None):
        self.title, self.choose, self.active = title, choose, active
        w, h = screen_size
        bw, bh, gap = (w - 120 - (columns - 1) * 10) // columns, 58, 10
        rows = (len(labels) + columns - 1) // columns
        top = max(90, (h - (rows * (bh + gap) + 110)) // 2)
        self.panel = pygame.Rect(40, top - 60, w - 80, rows * (bh + gap) + 140)
        self.buttons = []
        for i, label in enumerate(labels):
            r, c = divmod(i, columns)
            self.buttons.append(Button(label, (60 + c * (bw + 10), top + r * (bh + gap), bw, bh), label))
        self.cancel = Button("Cancel", (w // 2 - 90, top + rows * (bh + gap) + 6, 180, 54), None)

    def press(self, x, y):
        """True when the picker should close."""
        for b in self.buttons:
            if b.rect.collidepoint(x, y):
                self.choose(b.action)
                return True
        return self.cancel.rect.collidepoint(x, y) or not self.panel.collidepoint(x, y)

    def draw(self, screen, fonts):
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        pygame.draw.rect(screen, (28, 31, 38), self.panel, border_radius=14)
        text(screen, self.title, (self.panel.centerx, self.panel.y + 30), fonts.big, FG, centre=True)
        for b in self.buttons:
            button(screen, fonts, b, active=(b.label == self.active))
        button(screen, fonts, self.cancel)
