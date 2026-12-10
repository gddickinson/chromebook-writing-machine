"""Sky tonight: python3 main.py [--screenshot PREFIX]. Run by ~/.local/bin/sky in cage."""
import datetime as dt
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(LIB, "ghost_art"), os.path.join(LIB, "ghost_map")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")


class FakeLocator:
    def __init__(self, fix): self.f = fix
    def fix(self): return self.f
    def stop(self): pass


def screenshots(prefix):
    import pygame
    import place
    from ui import SkyScreen
    place.remember = lambda fix: None                      # don't overwrite the real last place
    screen = pygame.display.set_mode((1366, 768))
    chi = {"lat": 41.88, "lon": -87.63, "source": "gps"}
    tz = dt.timezone(dt.timedelta(hours=-6))
    shots = [("evening", chi, dt.datetime(2026, 12, 9, 21, 0, tzinfo=tz), None),
             ("day", chi, dt.datetime(2026, 12, 10, 13, 0, tzinfo=tz), None),
             ("dusk", chi, dt.datetime(2026, 12, 9, 17, 0, tzinfo=tz), None),
             ("moon", {"lat": 51.5, "lon": -0.13, "source": "ip", "place": "London"},
              dt.datetime(2026, 12, 25, 22, 0, tzinfo=dt.timezone.utc), "Moon"),
             ("south", {"lat": -33.9, "lon": 151.2, "source": "ip", "place": "Sydney"},
              dt.datetime(2026, 12, 9, 11, 0, tzinfo=dt.timezone.utc), "star")]
    for name, fix, when, tap in shots:
        s = SkyScreen(screen, FakeLocator(fix), now=when)
        t0 = time.time(); s.draw(t0); took = time.time() - t0
        if tap:
            hits = [h for h in s.chart.hits if (h[3] == tap if tap != "star" else h[2] == "star" and h[3])]
            s.tapped = hits[0] if hits else None
            s.draw(t0)
        pygame.image.save(screen, f"{prefix}-{name}.png")
        print(f"{name}: drawn in {took:.2f} s")


def main(argv):
    if "--screenshot" in argv:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init(); pygame.font.init()
    if "--screenshot" in argv:
        screenshots(argv[argv.index("--screenshot") + 1])
        return 0
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Sky tonight")
    from ui import SkyScreen
    return SkyScreen(screen).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
