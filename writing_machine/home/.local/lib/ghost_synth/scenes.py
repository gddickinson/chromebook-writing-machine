"""Ambient scenes: slow beds plus generative notes that never quite repeat.

Each scene sets the beds (drone/ocean/rain), a scale and a rhythm of soft bells. `Scene.update(now)`
is called every frame by the UI; it rings a bell when one is due and moves the drone's chord now and
then. `density` (0.5 calm .. 2 busy) scales how often notes come.
"""
import random

from engine import SCALES, hz

SCENES = {
    #         beds (drone, ocean, rain), root, scale, gap between notes (s), note range (octaves above root),
    #         bell: (ratio, decay s, amp)
    "Night": dict(beds=(0.22, 0.0, 0.0), root=45, scale="Minor pentatonic", gap=(3.0, 8.0),
                  octaves=(1, 3), bell=(1.4142, 6.0, 0.10)),
    "Ocean": dict(beds=(0.12, 0.65, 0.0), root=50, scale="Pentatonic", gap=(6.0, 14.0),
                  octaves=(1, 3), bell=(3.5, 5.0, 0.08)),
    "Rain": dict(beds=(0.14, 0.0, 0.35), root=52, scale="Dorian", gap=(0.6, 2.8),
                 octaves=(2, 4), bell=(2.0, 2.5, 0.06)),
    "Space": dict(beds=(0.30, 0.0, 0.0), root=38, scale="Whole tone", gap=(4.0, 10.0),
                  octaves=(2, 4), bell=(1.0, 8.0, 0.09)),
    "Garden": dict(beds=(0.10, 0.0, 0.08), root=55, scale="Major", gap=(1.5, 5.0),
                   octaves=(1, 3), bell=(3.5, 3.5, 0.07)),
}
CHORD_EVERY = (25.0, 45.0)          # seconds between drone root moves
DRONE_DEGREES = [0, 0, 5, 7, 3, 8]  # semitones the drone wanders between (minor-ish, always calm)


class Scene:
    def __init__(self, engine, name, density=1.0, on_note=None):
        self.engine, self.name, self.density = engine, name, density
        self.cfg = SCENES[name]
        self.on_note = on_note           # UI callback(note, x 0..1) to draw something
        self.next_note = 0.0
        self.next_chord = 0.0
        d, o, r = self.cfg["beds"]
        engine.beds(drone=d, ocean=o, rain=r, drone_hz=hz(self.cfg["root"] - 12))

    def scale_notes(self):
        steps = SCALES[self.cfg["scale"]]
        lo, hi = self.cfg["octaves"]
        return [self.cfg["root"] + 12 * o + s for o in range(lo, hi) for s in steps]

    def update(self, now):
        if now >= self.next_note:
            notes = self.scale_notes()
            n = random.choice(notes)
            ratio, decay, amp = self.cfg["bell"]
            self.engine.bell(hz(n), amp=amp * random.uniform(0.6, 1.0), ratio=ratio,
                             decay=decay * random.uniform(0.8, 1.2))
            if self.on_note:
                self.on_note(n, (notes.index(n) + 0.5) / len(notes))
            if random.random() < 0.25:   # sometimes a gentle second note a beat later
                self.next_note = now + random.uniform(0.25, 0.6)
            else:
                lo, hi = self.cfg["gap"]
                self.next_note = now + random.uniform(lo, hi) / max(0.25, self.density)
        if now >= self.next_chord:
            root = self.cfg["root"] - 12 + random.choice(DRONE_DEGREES)
            self.engine.beds(*self.cfg["beds"], drone_hz=hz(root))
            self.next_chord = now + random.uniform(*CHORD_EVERY)

    def stop(self):
        self.engine.beds(0, 0, 0)
