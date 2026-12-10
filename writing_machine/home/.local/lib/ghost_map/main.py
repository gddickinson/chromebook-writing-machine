"""World map with your location: python3 main.py [--screenshot PREFIX]. Run by ~/.local/bin/world-map in cage."""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")


class FakeLocator:
    """For screenshots: a fixed GPS fix (or an internet estimate) without a device."""
    def __init__(self, fix):
        self.f = fix

    def fix(self):
        return self.f

    def stop(self):
        pass


def screenshots(prefix):
    import pygame
    from ui import MapScreen
    screen = pygame.display.set_mode((1366, 768))
    gps = {"lat": 41.8781, "lon": -87.6298, "source": "gps", "sats": 9, "alt": 182.0, "speed_kmh": 0.0}
    shots = [("world", None, None), ("region", gps, 6.0), ("city", gps, 10.0),
             ("approx", {"lat": 51.5072, "lon": -0.1276, "source": "ip", "place": "London, England, United Kingdom"}, 7.0),
             ("alps", {"lat": 46.3, "lon": 9.5, "source": "ip", "place": "test"}, 7.2),
             ("usa", {"lat": 39.0, "lon": -96.0, "source": "ip", "place": "test"}, 4.3),
             ("himalaya", {"lat": 29.5, "lon": 85.0, "source": "ip", "place": "test"}, 5.6)]
    if os.environ.get("GHOST_MAP_TILES") or "--osm" in sys.argv:   # OpenStreetMap detail (tiles on the card)
        place = lambda lat, lon: {"lat": lat, "lon": lon, "source": "gps", "sats": 8, "alt": None, "speed_kmh": 0.0}
        shots += [("osm-region", place(39.1, -94.6), 8.4), ("osm-dallas", place(32.78, -96.80), 11.0),
                  ("osm-downtown", place(32.7795, -96.8010), 15.2), ("osm-houston", place(29.76, -95.37), 13.0),
                  ("osm-sanantonio", place(29.4241, -98.4936), 16.4), ("osm-chicago", gps, 12.5),
                  ("osm-manhattan", place(40.7580, -73.9855), 15.4), ("osm-honolulu", place(21.3069, -157.8583), 14.2)]
    for name, fix, zoom in shots:
        m = MapScreen(screen, FakeLocator(fix))
        if fix:
            m.centred_once = True
            m.where()
            m.view.scale = 256 * 2 ** zoom; m.view.clamp(); m.dirty = True
        t = time.time(); m.draw(time.time()); took = time.time() - t
        first = took
        while m.pending and time.time() - t < 60:          # OpenStreetMap tiles arriving: draw until complete
            while m.osm.busy():
                time.sleep(0.05)
            m.osm.changed, m.dirty = False, True
            t1 = time.time(); m.draw(time.time()); took = time.time() - t1
        pygame.image.save(screen, f"{prefix}-{name}.png")
        print(f"{name}: drawn in {took:.2f} s (first picture {first:.2f} s, complete after {time.time() - t:.1f} s)")


def main(argv):
    if "--screenshot" in argv:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init(); pygame.font.init()
    if "--screenshot" in argv:
        screenshots(argv[argv.index("--screenshot") + 1])
        return 0
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("World map")
    from ui import MapScreen
    return MapScreen(screen).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
