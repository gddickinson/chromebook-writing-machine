"""Ghost Graph: python3 main.py [--screenshot PREFIX]. Run by ~/.local/bin/graph inside cage.

--screenshot renders the main screens to PREFIX-*.png without a display. It never touches ~/writing or the app's
saved state: saves, the last-graph file and the data folder all point into a temporary folder.
"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "ghost_art")]
os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")   # cage has no decorations


def screenshots(prefix):
    import pygame
    import data
    import store
    tmp = tempfile.mkdtemp(prefix="ghost-graph-shot-")
    store.DIR, store.STATE, data.ROOT = os.path.join(tmp, "graphs"), os.path.join(tmp, "last.json"), tmp
    with open(os.path.join(tmp, "titration.csv"), "w") as fh:
        fh.write("base added (mL),pH\n" + "\n".join(f"{v},{p}" for v, p in [
            (0, 2.9), (5, 4.1), (10, 4.6), (15, 5.0), (20, 5.6), (22, 6.2), (24, 7.4), (25, 8.7), (26, 10.9),
            (28, 11.6), (30, 11.9), (35, 12.2)]))
    from app import App
    from model import Graph
    from examples import DATASETS, GALLERY
    screen = pygame.display.set_mode((1366, 768))
    app = App(screen)
    now = time.time()

    def shot(name):
        app.toaster.until, app.plot.moved_at = 0, 0.0
        app.draw(now)
        pygame.image.save(screen, f"{prefix}-{name}.png")
        print("saved", f"{prefix}-{name}.png")

    def example(title):
        app.gallery.open("example", next(ex for ex in GALLERY if ex["title"] == title))

    app.plot.tap(app.plot.view.sx(1.2), app.plot.view.sy(0.93))          # trace sin x
    shot("start")
    example("Moving a parabola")
    shot("sliders")
    example("Roots and turning points")
    shot("roots")
    app.plot.picked = next((p for p in app.plot.points if p.kind == "max"), None)
    shot("picked")
    app.plot.picked = None
    app.plot.button("Area")
    for x in (0.4, 3.6):
        app.plot.tap(app.plot.view.sx(x), app.plot.view.sy(x ** 3 - 6 * x * x + 9 * x - 2))
    shot("area")
    app.plot.button("Area")
    for title, name in (("Rose", "rose"), ("Spirograph", "spirograph"), ("Butterfly", "butterfly"),
                        ("Shading", "shading"), ("Building a square wave", "fourier")):
        example(title)
        shot(name)
    example("Sine waves")
    app.show("Table")
    shot("table")
    app.show("Data")
    shot("data")
    app.data.use_sample(DATASETS[2])
    shot("data-logistic")
    app.data.use_file(os.path.join(tmp, "titration.csv"))
    app.data.kind = "logistic"
    app.data.refit()
    shot("data-file")
    app.data.use_sample(DATASETS[0])
    app.set_graph(Graph(title="Enzyme"))
    app.data.add_to_graph()
    shot("data-graph")
    app.show("Examples")
    shot("gallery")
    app.show("Graph")
    app.panel.select(app.graph.entries[-1])
    app.panel.new_line(app.graph.entries[-1])
    for ch in "y = 2x +":
        app.panel.text_input(ch)
    shot("typing")
    path = store.save_picture(app.picture(), "picture")
    os.replace(path, f"{prefix}-picture.png")
    print("saved", f"{prefix}-picture.png")
    import shutil
    shutil.rmtree(tmp)


def main(argv):
    shot = argv[argv.index("--screenshot") + 1] if "--screenshot" in argv else None
    if shot:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    pygame.display.init()
    pygame.font.init()
    if shot:
        screenshots(shot)
        return 0
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Ghost Graph")
    from app import App
    return App(screen).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
