"""Drawing pad: python3 main.py [--screenshot out.png]. Run by ~/.local/bin/drawpad inside cage."""
import math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")


def screenshot(out):
    """Draw with simulated fingers (the touch path), test undo, paper and save, then save a picture."""
    import pygame
    import pad as padmod
    padmod.SAVE_DIR = "/tmp/drawpad-test"
    p = padmod.Pad(pygame.display.set_mode((1366, 768)))
    W, H = p.w, p.h
    E = pygame.event.Event

    def finger(fid, pts):
        p.handle(E(pygame.FINGERDOWN, finger_id=fid, x=pts[0][0] / W, y=pts[0][1] / H, touch_id=0))
        for x, y in pts[1:]:
            p.handle(E(pygame.FINGERMOTION, finger_id=fid, x=x / W, y=y / H, touch_id=0))
        p.handle(E(pygame.FINGERUP, finger_id=fid, x=pts[-1][0] / W, y=pts[-1][1] / H, touch_id=0))

    def tap(kind, value):
        rect = next(r for r, (k, v) in p.buttons if k == kind and v == value)
        p.handle(E(pygame.FINGERDOWN, finger_id=9, x=rect.centerx / W, y=rect.centery / H, touch_id=0))
        p.handle(E(pygame.FINGERUP, finger_id=9, x=rect.centerx / W, y=rect.centery / H, touch_id=0))

    circle = [(400 + 120 * math.cos(a / 20), 400 + 120 * math.sin(a / 20)) for a in range(0, 126)]
    tap("size", "L"); tap("colour", padmod.COLOURS[6]); finger(1, circle)
    tap("colour", padmod.COLOURS[2]); finger(2, [(700 + i * 6, 300 + 80 * math.sin(i / 8)) for i in range(80)])
    tap("size", "S"); finger(3, [(200, 650), (1200, 650)])
    tap("action", "Undo")                                  # removes the straight line
    tap("colour", padmod.COLOURS[4]); tap("size", "M")
    finger(4, [(900, 500), (1000, 600)]); finger(5, [(1000, 500), (900, 600)])
    p.draw(time.time()); pygame.image.save(p.screen, out)
    tap("action", "Paper"); p.draw(time.time()); pygame.image.save(p.screen, out.replace(".png", "-white.png"))
    tap("action", "Save")
    print("saved drawing:", os.listdir(padmod.SAVE_DIR), "undo steps kept:", len(p.history))


def main(argv):
    if "--screenshot" in argv:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init(); pygame.font.init()
    if "--screenshot" in argv:
        screenshot(argv[argv.index("--screenshot") + 1]); return 0
    from pad import Pad
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Drawing pad")
    return Pad(screen).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
