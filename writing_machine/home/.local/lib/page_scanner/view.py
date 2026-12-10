"""Drawing helpers for the scanner: colours, fonts, buttons, camera pictures as pygame surfaces, wrapped text."""
import cv2
import numpy as np
import pygame

BAR_H = 64
BG, PANEL, BTN, FG, DIM = (22, 24, 29), (30, 34, 44), (46, 52, 66), (220, 224, 232), (130, 138, 152)
ACCENT, GOOD, WARN, REC = (97, 175, 239), (152, 195, 121), (229, 192, 123), (224, 108, 117)


class Fonts:
    def __init__(self):
        f = "Inter,DejaVu Sans"
        self.ui, self.small = pygame.font.SysFont(f, 20), pygame.font.SysFont(f, 17)
        self.title, self.big = pygame.font.SysFont(f, 24, bold=True), pygame.font.SysFont(f, 30, bold=True)
        self.text = pygame.font.SysFont("Bitstream Charter,DejaVu Serif", 18)


def to_surface(img):
    """BGR or greyscale numpy picture -> pygame Surface."""
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    else:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    return pygame.image.frombuffer(np.ascontiguousarray(img).tobytes(), (w, h), "RGB")


def fit(img, box):
    """Scale a numpy picture to fit inside box (pygame Rect): (surface, placed rect, scale)."""
    h, w = img.shape[:2]
    k = min(box.w / w, box.h / h)
    small = cv2.resize(img, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
    surf = to_surface(small)
    return surf, surf.get_rect(center=box.center), k


def button(screen, fonts, rect, label, colour=BTN, text_colour=FG, enabled=True):
    pygame.draw.rect(screen, colour if enabled else (36, 40, 50), rect, border_radius=12)
    img = fonts.ui.render(label, True, text_colour if enabled else DIM)
    screen.blit(img, img.get_rect(center=rect.center))


def wrap(font, text, width):
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            trial = (line + " " + word).strip()
            if font.size(trial)[0] > width and line:
                lines.append(line); line = word
            else:
                line = trial
        lines.append(line)
    return lines


def outline(screen, pts, colour, width=4):
    pygame.draw.lines(screen, colour, True, [tuple(map(int, p)) for p in pts], width)
    for p in pts:
        pygame.draw.circle(screen, colour, tuple(map(int, p)), 9)
