"""Calculator: python3 main.py [--screenshot out.png]. Run by ~/.local/bin/calc inside cage."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")   # cage has no decorations


def main(argv):
    shot = argv[argv.index("--screenshot") + 1] if "--screenshot" in argv else None
    if shot:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init(); pygame.font.init()
    screen = pygame.display.set_mode((1366, 768)) if shot else pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Calculator")
    import history
    if shot:
        history.STORE = "/tmp/calc-shot-history.json"
    from ui import Calculator
    calc = Calculator(screen)
    if shot:
        import time
        for keys in ("12×(3+4)", "<eq>", "√2", "<eq>", "sin(30)+cos(60)", "<eq>", "2π×6.5"):
            for k in ([keys] if keys.startswith("<") else list(keys)):
                calc.press_key({"*": "×"}.get(k, k)) if not keys.startswith("<") else calc.press_key(keys)
        calc.draw(time.time()); pygame.image.save(screen, shot)
        calc.press_key("<ac>"); [calc.press_key(k) for k in "1÷0"]; calc.press_key("<eq>")
        calc.draw(time.time()); pygame.image.save(screen, shot.replace(".png", "-error.png"))
        calc.ti.open, calc.ti.numbers, calc.ti.message = True, {"A": 42.0, "B": 3.14159265, "N": 1729.0}, "Pretend TI-84 numbers."
        calc.draw(time.time()); pygame.image.save(screen, shot.replace(".png", "-ti84.png"))
        os.remove(history.STORE)
        print("saved", shot)
        return 0
    return calc.run()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
