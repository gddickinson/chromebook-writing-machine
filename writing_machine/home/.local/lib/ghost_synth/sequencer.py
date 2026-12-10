"""Drum sequencer: plays a groove on the DrumKit with sample-accurate timing (pyo Seq + Counter).

Each track's step velocities live in a DataTable; the step counter reads them, and a hit fires
where the velocity is above zero. Once per bar (at the start of the last step) `_bar_end` builds
the next bar: the arrangement's level and fills, your manual "Fill" and level, Auto-follow, and
"Song" (your saved grooves in turn).

Level modes: "Arranged" (levels from the arrangement), "Auto" (follows your playing: waits for your
first touch, builds up as you play more, fills before it rises, stops after you stop), or a fixed
level 0..3.
"""
import random, time

from pyo import Counter, Compare, DataTable, Select, Seq, TableIndex, TrigFunc

from drumkit import DrumKit
from grooves import VELOCITY, crash, from_preset, load_slots, variant, with_fill
from kits import TRACKS
from presets import ARRANGEMENTS

MAX_STEPS = 32
LEVEL_MODES = ["Arranged", "Auto", 0, 1, 2, 3]
IDLE_STOP = 14.0                # Auto: seconds without playing before the drums end the song


class Sequencer:
    def __init__(self):
        self.groove = from_preset("Pop")
        self.clock = Seq(time=0.15, seq=[1, 1])
        self.counter = Counter(self.clock, min=0, max=16)
        self.tables = [DataTable(MAX_STEPS) for _ in TRACKS]
        self.vels = [TableIndex(t, self.counter) for t in self.tables]
        self.trigs = [self.clock * Compare(v, 0.001, ">") for v in self.vels]
        self.kit = DrumKit(self.trigs, self.vels)
        self.bar_select = Select(self.counter, value=15)
        self.bar_func = TrigFunc(self.bar_select, self._bar_end)
        self.rng = random.Random()
        self.state = "stopped"          # stopped | waiting | playing | ending
        self.level_mode = "Arranged"
        self.bar, self.level, self.prev_fill = 0, 2, False
        self.fill_now, self.rise_to = False, None
        self.notes, self.fingers, self.last_note = [], 0, 0.0
        self.taps = []
        self.song_slot, self.reshape = -1, False
        self.apply_groove()

    # --- groove and settings --------------------------------------------------------------
    def apply_groove(self):
        """Tempo, swing, length and kit from self.groove (bar boundaries or when stopped)."""
        g = self.groove
        spb = max(1, g["steps"] // g["beats"])
        self.clock.time = 60.0 / g["tempo"] / spb
        s = g.get("swing", 0.0) if spb % 2 == 0 else 0.0
        self.clock.seq = [1 + s, 1 - s]
        self.counter.max = g["steps"]
        self.bar_select.value = g["steps"] - 1
        if self.kit.kit != g["kit"]:
            self.kit.set_kit(g["kit"])

    def set_groove(self, g):
        self.groove = g
        self.reshape = True
        if self.state != "playing":
            self.apply_groove()
        self.write(variant(g, self.current_level()))

    def set_tempo(self, bpm):
        self.groove["tempo"] = int(max(40, min(220, bpm)))
        self.apply_groove()

    def set_swing(self, s):
        self.groove["swing"] = round(max(0.0, min(0.4, s)), 2)
        self.apply_groove()

    def set_kit(self, name):
        self.groove["kit"] = name
        self.kit.set_kit(name)

    def tap(self):
        now = time.time()
        self.taps = [t for t in self.taps if now - t < 2.5] + [now]
        if len(self.taps) >= 3:
            gaps = [b - a for a, b in zip(self.taps, self.taps[1:])]
            self.set_tempo(60.0 / (sum(gaps) / len(gaps)))

    def edited(self):
        """The grid was changed by hand: hear it from the next step."""
        self.write(variant(self.groove, self.current_level()))

    # --- transport ------------------------------------------------------------------------
    def start(self):
        if self.level_mode == "Auto" and time.time() - self.last_note > 2.0:
            self.state = "waiting"      # starts on your first touch
            return
        self._go()

    def _go(self):
        self.apply_groove()
        self.bar, self.prev_fill, self.rise_to, self.reshape = 0, False, None, False
        self.level = 1 if self.level_mode == "Auto" else self.current_level()
        self.write(variant(self.groove, self.level))
        self.counter.reset()
        self.clock.play()
        self.state = "playing"

    def stop(self):
        self.clock.stop()
        self.state = "stopped"

    def toggle(self):
        self.stop() if self.state in ("playing", "waiting", "ending") else self.start()

    def position(self):
        return int(self.counter.get()) if self.state in ("playing", "ending") else -1

    # --- following the player -------------------------------------------------------------
    def note(self):
        """The player started a note (called by the UI)."""
        now = time.time()
        self.notes = [t for t in self.notes if now - t < 4.0] + [now]
        self.last_note = now
        if self.state == "waiting":
            self._go()

    def follow_level(self):
        now = time.time()
        rate = len([t for t in self.notes if now - t < 4.0]) / 4.0
        held = self.fingers
        lvl = 0 if rate < 0.4 and not held else 1 if rate < 1.2 else 2 if rate < 2.5 else 3
        return min(3, lvl + (1 if held >= 2 else 0))

    def current_level(self):
        if isinstance(self.level_mode, int):
            return self.level_mode
        if self.level_mode == "Auto":
            return self.level
        arr = ARRANGEMENTS[self.groove.get("arrangement", "Steady")]
        return arr[self.bar % len(arr)][0]

    # --- once per bar ---------------------------------------------------------------------
    def _bar_end(self):
        if self.state == "ending":
            self.clock.stop()
            self.state = "waiting" if self.level_mode == "Auto" else "stopped"
            return
        if self.state != "playing":
            return
        self.bar += 1
        g = self.groove
        arrangement = g.get("arrangement", "Steady")
        arr = ARRANGEMENTS.get(arrangement, ARRANGEMENTS["Steady"])
        level, fill = arr[self.bar % len(arr)]
        if arrangement.startswith("Song") and self.bar % len(arr) == 0:
            self._next_song_groove()
            g = self.groove
        if self.reshape:
            self.apply_groove(); self.reshape = False
        if isinstance(self.level_mode, int):
            level = self.level_mode
        elif self.level_mode == "Auto":
            if time.time() - self.last_note > IDLE_STOP:
                self.state = "ending"
                ending = {t: [0] * g["steps"] for t in TRACKS}
                ending["kick"][0], ending["open"][0] = 3, 3
                self.write(ending)
                return
            if self.rise_to is not None:
                level, self.rise_to = self.rise_to, None
            else:
                target = self.follow_level()
                if target > self.level:
                    level, fill, self.rise_to = self.level, True, target   # fill, then rise
                else:
                    level = target
        if self.fill_now:
            fill, self.fill_now = True, False
        grid = variant(g, level)
        if fill:
            grid = with_fill(grid, g, self.rng, beats=2 if level >= 3 else 1)
        if self.prev_fill:
            grid = crash(grid)
        self.prev_fill, self.level = fill, level
        self.write(grid)

    def _next_song_groove(self):
        mine = [s for s in load_slots() if s]
        if not mine:
            return
        self.song_slot = (self.song_slot + 1) % len(mine)
        nxt = dict(mine[self.song_slot])
        nxt["arrangement"] = self.groove.get("arrangement")
        self.groove, self.reshape = nxt, True

    def write(self, grid):
        n = self.groove["steps"]
        for i, t in enumerate(TRACKS):
            row = [VELOCITY[v] for v in grid.get(t, [0] * n)[:n]]
            self.tables[i].replace(row + [0.0] * (MAX_STEPS - len(row)))
