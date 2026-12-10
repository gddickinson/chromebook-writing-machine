"""The ghost for pygame apps (synth, calculator): ghost_surface(height, mood, alpha) -> cached Surface,
and draw_floating(screen, x, y, height, mood, t) which bobs the ghost gently (t = time in seconds)."""
import io, math

import pygame

from art import ghost_svg

_cache = {}


def ghost_surface(height, mood="happy", alpha=255):
    key = (int(height), mood, alpha)
    if key not in _cache:
        svg = ghost_svg(int(height), mood).encode()
        surf = pygame.image.load(io.BytesIO(svg), "ghost.svg").convert_alpha()
        if alpha < 255:
            surf.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        _cache[key] = surf
    return _cache[key]


def draw_floating(screen, x, y, height, mood="happy", t=0.0, alpha=255, bob=6):
    """Centre-top at (x, y); bobs up and down by `bob` pixels."""
    surf = ghost_surface(height, mood, alpha)
    dy = math.sin(t * 1.6) * bob
    screen.blit(surf, (int(x - surf.get_width() / 2), int(y + dy)))
    return surf.get_rect(topleft=(int(x - surf.get_width() / 2), int(y + dy)))
