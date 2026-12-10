"""Page scanner: python3 main.py [--portrait] [--test PREFIX | --test-portrait PREFIX]. Run by ~/.local/bin/scanner
(and ~/.local/bin/portraits, which starts in Funny portraits) in cage.
--test: a fake camera shows a made-up photo of a printed page; every step is screenshotted to PREFIX-*.png and
the scan is saved in a temporary folder (never in ~/writing)."""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")


class FakeCamera:
    def __init__(self, frame): self.frame, self.error, self.n = frame, None, 0
    def latest(self): self.n += 1; return self.frame, self.n
    def stop(self): pass


def test_frame(pygame):
    """A printed page at an angle on a desk, unevenly lit, slightly blurred: like the webcam sees it."""
    import cv2
    import numpy as np
    W, H = 850, 1100
    surf = pygame.Surface((W, H)); surf.fill((246, 244, 236))
    f, big = pygame.font.SysFont("DejaVu Serif", 26), pygame.font.SysFont("DejaVu Serif", 40, bold=True)
    surf.blit(big.render("Field notes", True, (30, 30, 35)), (70, 60))
    words = ("Mechanosensitive ion channels convert physical forces into electrical signals. PIEZO1 opens when "
             "the membrane is stretched, letting calcium flow into the cell. It helps red blood cells control their "
             "volume and lets blood vessels sense flow.").split()
    y, line = 150, ""
    for w in words + ["."]:
        if f.size(line + " " + w)[0] > W - 140 or w == ".":
            surf.blit(f.render(line, True, (30, 30, 35)), (70, y)); y += 40; line = w
        else:
            line = (line + " " + w).strip()
    pg = pygame.surfarray.array3d(surf).swapaxes(0, 1)[:, :, ::-1].copy()
    rng = np.random.default_rng(3)
    desk = (np.full((720, 1280, 3), (70, 90, 110), np.float32) + rng.normal(0, 12, (720, 1280, 3))).clip(0, 255)
    dst = np.float32([[440, 40], [960, 60], [930, 700], [400, 680]])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), dst)
    out = cv2.warpPerspective(pg, M, (1280, 720), dst=desk.astype(np.uint8), borderMode=cv2.BORDER_TRANSPARENT)
    out = (out * np.linspace(0.7, 1.05, 1280)[None, :, None]).clip(0, 255).astype(np.uint8)
    return cv2.GaussianBlur(out, (3, 3), 0.9)


def test(prefix):
    import pygame
    from ui import ScannerScreen
    screen = pygame.display.set_mode((1366, 768))
    root = tempfile.mkdtemp(prefix="scan-test-")
    s = ScannerScreen(screen, FakeCamera(test_frame(pygame)), root=root)
    t = time.time()

    def step(name, until, limit=60):
        nonlocal t
        end = time.time() + limit
        while not until() and time.time() < end:
            t += 0.1; s.update(t); s.draw(t)
        s.draw(t)
        pygame.image.save(screen, f"{prefix}-{name}.png")
        print(name, "state:", s.state)
    step("live", lambda: s.steady_since is not None and t - s.steady_since > 0.6)
    step("review", lambda: s.state == "review")
    s.adjust(); step("corners", lambda: True)
    s.corners_done(); s.keep(); s.finish()
    step("reading", lambda: True)
    step("done", lambda: s.state == "done", limit=120)
    print("saved:", s.saved_path)
    print(open(s.saved_path).read())
    print("files:", sorted(os.listdir(root)), sorted(os.listdir(os.path.join(root, "images"))))


def test_portrait(prefix):
    """Every style on a made-up picture (a face-like drawing on a grid), live and photo screens."""
    import cv2
    import numpy as np
    import pygame
    import funhouse as F
    from portrait_ui import PortraitScreen
    img = np.full((720, 1280, 3), 235, np.uint8)
    for x in range(0, 1280, 40):
        cv2.line(img, (x, 0), (x, 719), (190, 200, 210), 1)
    for y in range(0, 720, 40):
        cv2.line(img, (0, y), (1279, y), (190, 200, 210), 1)
    cv2.ellipse(img, (640, 300), (130, 170), 0, 0, 360, (150, 180, 220), -1)          # a face
    for ex in (590, 690):
        cv2.circle(img, (ex, 270), 18, (60, 40, 30), -1)
    cv2.ellipse(img, (640, 370), (50, 22), 0, 0, 180, (60, 60, 160), 6)
    cv2.rectangle(img, (470, 470), (810, 719), (120, 90, 70), -1)                       # shoulders
    screen = pygame.display.set_mode((1366, 768))
    s = PortraitScreen(screen, FakeCamera(img), save_dir=tempfile.mkdtemp(prefix="portrait-test-"))
    s.face = (640, 300, 300)
    s.update(time.time()); s.draw(time.time())
    pygame.image.save(screen, f"{prefix}-live.png")
    s.look = "Colour"
    for st in F.STYLES:
        s.style = st; s.snap(); s.draw(time.time())
        t = time.time()
        found = F.scanner_warp(img)[0] is not None if st == "Scanner warp" else F.warp(img, st, (640, 300), 150, 2)
        took = time.time() - t
        pygame.image.save(screen, f"{prefix}-{st.replace(' ', '_')}.png")
        print(f"{st}: full-size photo in {took * 1000:.0f} ms" + (f", outline found: {found}" if st == "Scanner warp" else ""))
    s.save(); print(s.message, os.listdir(s.save_dir))


def main(argv):
    if "--test-portrait" in argv:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        import pygame
        pygame.display.init(); pygame.font.init()
        test_portrait(argv[argv.index("--test-portrait") + 1])
        return 0
    if "--test" in argv:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init(); pygame.font.init()
    if "--test" in argv:
        test(argv[argv.index("--test") + 1])
        return 0
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Page scanner")
    from camera import Camera
    from portrait_ui import PortraitScreen
    from ui import ScannerScreen
    camera = Camera().start()
    which = "portrait" if "--portrait" in argv else "scanner"
    try:
        while which:                                   # Portraits <-> Pages buttons switch screens
            s = (PortraitScreen if which == "portrait" else ScannerScreen)(screen, camera)
            s.run()
            which = s.switch
    finally:
        camera.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
