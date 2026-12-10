"""Ghost Synth: python3 ~/.local/lib/ghost_synth/main.py [--test-audio out.wav | --screenshot out.png]"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ghost_art"))


def test_audio(path):
    """Render 12 s offline: an Ocean scene plus a played chord (checks the engine without speakers)."""
    import engine as en
    from scenes import Scene
    eng = en.Engine(offline=path, seconds=12)
    eng.server.stop()                      # offline: build everything, then render in one go
    sc = Scene(eng, "Night")
    sc.update(0.0)
    for v, n in zip(eng.voices, (57, 60, 64)):
        v.on(en.hz(n), 0.6)
    eng.bell(en.hz(76)); eng.bell(en.hz(79), decay=6)
    eng.server.start()                     # offline mode renders dur seconds then returns
    print("wrote", path)


class FakeMic:
    """Stands in for the microphone in screenshots: a steady 442 Hz note."""
    def __init__(self): self.level, self.error, self.on_hop, self.pts = 3000.0, None, None, []
    def start(self): return self
    def stop(self): pass
    def recent(self, seconds):
        now = time.time()
        return [(now - k * 0.02, 442.0, 0.95, 3000.0) for k in range(12)] if not self.pts else self.pts
    def latest(self): return self.recent(1)[0]


def mic_shots(app, screen, shot):
    import pygame
    ms = app.micscreen
    ms.mic_factory = FakeMic
    app.drum.picker = None
    app.set_mode("Mic"); app.draw()
    pygame.image.save(screen, shot.replace(".png", "-tuner.png"))
    ms.set_tool("Hum a tune")
    ms.notes = [(0.0, 0.4, 60.1), (0.5, 0.4, 62.2), (1.0, 0.4, 63.8), (1.5, 0.3, 60.0), (2.0, 0.8, 67.1)]
    ms.hum_state = "done"; app.draw()
    pygame.image.save(screen, shot.replace(".png", "-hum.png"))
    ms.set_tool("Clap tempo")
    for k in range(200):                         # quiet room, then 5 claps at 96 BPM
        t = k * 0.0232
        loud = any(abs(t - (0.5 + i * 0.625)) < 0.0116 for i in range(5))
        if ms.claps.feed(t, 9000.0 if loud else 150.0):
            ms.flash.append(time.time() - 4.6 + t)
    app.tick(time.time()); app.draw()
    pygame.image.save(screen, shot.replace(".png", "-claps.png"))
    print("tempo now", app.engine.drums.groove["tempo"])
    app.set_mode("Play")


def main(argv):
    if "--test-audio" in argv:
        return test_audio(argv[argv.index("--test-audio") + 1])
    shot = argv[argv.index("--screenshot") + 1] if "--screenshot" in argv else None
    if shot:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ.setdefault("SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR", "0")  # cage has no decorations: libdecor waits forever
    import pygame
    import engine as en
    from ui import App
    pygame.display.init(); pygame.font.init()  # not pygame.init(): its mixer would grab the sound card from pyo
    if shot:
        screen = pygame.display.set_mode((1366, 768))
    else:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(True)
    pygame.display.set_caption("Ghost Synth")
    eng = en.Engine(offline=os.devnull + ".wav" if shot else None, seconds=1) if shot else en.Engine()
    app = App(eng, screen)
    if shot:                                    # draw both modes with a few fake touches
        app.press(("f", 1), 400, 300); app.press(("f", 2), 900, 500)
        for i in range(15):
            app.scene_note(60 + i, i / 15); app.tick(time.time())
        app.draw(); pygame.image.save(screen, shot.replace(".png", "-play.png"))
        app.release(("f", 1)); app.release(("f", 2))
        app.set_mode("Ambient"); app.set_scene("Ocean"); app.draw()
        pygame.image.save(screen, shot.replace(".png", "-ambient.png"))
        from grooves import from_preset
        app.set_mode("Drums"); eng.drums.set_groove(from_preset("Funk")); app.draw()
        pygame.image.save(screen, shot.replace(".png", "-drums.png"))
        app.drum.pick_pattern(); app.draw()
        pygame.image.save(screen, shot.replace(".png", "-patterns.png"))
        mic_shots(app, screen, shot)
        print("saved", shot)
        return 0
    try:
        app.run(pygame.time.Clock())
    finally:
        eng.fade_out(0.3); time.sleep(0.35); eng.stop(); pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
