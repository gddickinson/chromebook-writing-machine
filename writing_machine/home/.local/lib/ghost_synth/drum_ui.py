"""Drum machine screens for Ghost Synth.

DrumScreen (the "Drums" mode): a grid of 8 drums x 16 (or 12) steps; tap a cell to cycle
off -> normal -> accent -> soft -> off; tap a drum's name to hear it. Two rows of controls:
  Start/Stop, tempo -/+ (tap the BPM to tap a tempo), swing, kit, level (Arranged/Auto/fixed), drum volume
  Pattern..., Arrangement..., Fill, Surprise me, Clear, Save..., Load..., steps 16/12
The strip (draw_strip/press_strip) sits under the Play and Ambient screens so the drums can be run
while performing: Start/Stop, pattern, level, Fill, volume and the beat.
"""
import time

import pygame

from grooves import blank, from_preset, load_slots, save_slot, surprise, valid_arrangement
from kits import KITS, TRACKS, label
from presets import ARRANGEMENTS, LEVEL_NAMES, PATTERNS
from sequencer import LEVEL_MODES
from pygame_ghost import draw_floating
from widgets import ACCENT, DIM, FG, GREEN, PANEL, WARM, Button, Picker, button, text

CELL_COLOURS = {0: (34, 38, 46), 1: (70, 96, 128), 2: ACCENT, 3: WARM}
CYCLE = {0: 2, 2: 3, 3: 1, 1: 0}
LABEL_W, ROW_H = 170, 62
STRIP_H = 70


def level_label(mode):
    return f"Level: {mode}" if isinstance(mode, str) else f"Level: {LEVEL_NAMES[mode]}"


class DrumScreen:
    def __init__(self, seq, size, fonts, top):
        self.seq, self.fonts = seq, fonts
        self.w, self.h = size
        self.top = top
        self.picker = None
        self.message, self.message_until = "", 0
        self.layout()

    # --- layout ---------------------------------------------------------------------------
    def layout(self):
        y2 = self.h - 70
        y1 = y2 - 70
        self.grid_rect = pygame.Rect(LABEL_W + 14, self.top + 12, self.w - LABEL_W - 28, y1 - self.top - 24)
        self.row_h = min(ROW_H, self.grid_rect.h // len(TRACKS))
        self.rows, x = [], 12

        def add(row, label, width, action, y):
            nonlocal x
            row.append(Button(label, (x, y, width, 60), action))
            x += width + 8
        r1, r2 = [], []
        add(r1, "start", 130, self.seq.toggle, y1)
        add(r1, "−", 56, lambda: self.seq.set_tempo(self.seq.groove["tempo"] - 2), y1)
        add(r1, "tempo", 170, self.seq.tap, y1)
        add(r1, "+", 56, lambda: self.seq.set_tempo(self.seq.groove["tempo"] + 2), y1)
        add(r1, "swing", 150, self.next_swing, y1)
        add(r1, "kit", 200, self.pick_kit, y1)
        add(r1, "level", 220, self.next_level, y1)
        add(r1, "−", 56, lambda: self.seq.kit.set_level(self.seq.kit.level.value - 0.1), y1)
        add(r1, "vol", 110, lambda: None, y1)
        add(r1, "+", 56, lambda: self.seq.kit.set_level(self.seq.kit.level.value + 0.1), y1)
        x = 12
        add(r2, "pattern", 230, self.pick_pattern, y2)
        add(r2, "arrangement", 260, self.pick_arrangement, y2)
        add(r2, "Fill", 100, self.fill, y2)
        add(r2, "Surprise me", 170, self.surprise, y2)
        add(r2, "Clear", 100, self.clear, y2)
        add(r2, "Save…", 110, self.pick_save, y2)
        add(r2, "Load…", 110, self.pick_load, y2)
        add(r2, "steps", 120, self.toggle_steps, y2)
        self.rows = r1 + r2

    def cell_rect(self, track, step):
        n = self.seq.groove["steps"]
        cw = self.grid_rect.w / n
        return pygame.Rect(int(self.grid_rect.x + step * cw) + 2, self.grid_rect.y + track * self.row_h + 2,
                           int(cw) - 4, self.row_h - 4)

    # --- actions --------------------------------------------------------------------------
    def say(self, msg):
        self.message, self.message_until = msg, time.time() + 3

    def next_swing(self):
        options = [0.0, 0.08, 0.15, 0.25, 0.33]
        cur = self.seq.groove.get("swing", 0.0)
        nxt = next((o for o in options if o > cur + 0.001), 0.0)
        self.seq.set_swing(nxt)

    def next_level(self):
        i = LEVEL_MODES.index(self.seq.level_mode)
        self.seq.level_mode = LEVEL_MODES[(i + 1) % len(LEVEL_MODES)]
        if isinstance(self.seq.level_mode, int):
            self.seq.level = self.seq.level_mode
        self.seq.edited()

    def fill(self):
        self.seq.fill_now = True

    def surprise(self):
        g = surprise(steps=self.seq.groove["steps"], beats=self.seq.groove["beats"])
        g["arrangement"] = self.seq.groove.get("arrangement", "Fill every 8")
        self.seq.set_groove(g)
        self.say(f"New groove: {g['kit']} kit, {g['tempo']} BPM")

    def clear(self):
        g = blank(self.seq.groove["steps"], self.seq.groove["beats"])
        for k in ("tempo", "swing", "kit", "arrangement"):
            g[k] = self.seq.groove[k]
        self.seq.set_groove(g)

    def toggle_steps(self):
        g = self.seq.groove
        steps = 12 if g["steps"] == 16 else 16
        beats = g["beats"]
        new = blank(steps, beats)
        for k in ("tempo", "swing", "kit", "arrangement", "name"):
            new[k] = g[k]
        for t in TRACKS:                       # keep hits that land on the same place in the bar
            for i, v in enumerate(g["grid"][t]):
                j = round(i * steps / g["steps"])
                if v and j < steps:
                    new["grid"][t][j] = max(new["grid"][t][j], v)
        self.seq.set_groove(new)

    def pick_pattern(self):
        def choose(name):
            g = from_preset(name)
            g["arrangement"] = self.seq.groove.get("arrangement", "Fill every 8")
            self.seq.set_groove(g)
        self.picker = Picker("Patterns", list(PATTERNS), choose, (self.w, self.h), 4, self.seq.groove["name"])

    def pick_kit(self):
        self.picker = Picker("Drum kits", list(KITS), self.seq.set_kit, (self.w, self.h), 4, self.seq.groove["kit"])

    def pick_arrangement(self):
        def choose(name):
            self.seq.groove["arrangement"] = valid_arrangement(name)
            if name.startswith("Song") and not any(load_slots()):
                self.say("Song plays your saved grooves: save some first (Save…)")
        self.picker = Picker("Arrangement (what happens bar by bar)", list(ARRANGEMENTS), choose,
                             (self.w, self.h), 3, self.seq.groove.get("arrangement"))

    def slot_labels(self):
        return [f"{i + 1}: " + (s["name"].split(": ", 1)[-1] if s else "(empty)") for i, s in enumerate(load_slots())]

    def pick_save(self):
        def choose(lbl):
            i = int(lbl.split(":")[0]) - 1
            kept = save_slot(i, self.seq.groove)
            self.seq.groove["name"] = kept["name"]
            self.say(f"Saved as {kept['name']}")
        self.picker = Picker("Save this groove (pattern, kit, tempo, swing, arrangement) to…",
                             self.slot_labels(), choose, (self.w, self.h), 4)

    def pick_load(self):
        slots = load_slots()
        labels = [lbl for lbl, s in zip(self.slot_labels(), slots) if s]
        if not labels:
            self.say("Nothing saved yet: use Save… first")
            return

        def choose(lbl):
            self.seq.set_groove(dict(slots[int(lbl.split(":")[0]) - 1]))
        self.picker = Picker("My grooves", labels, choose, (self.w, self.h), 4)

    # --- touch ----------------------------------------------------------------------------
    def press(self, x, y):
        if self.picker:
            if self.picker.press(x, y):
                self.picker = None
            return
        for b in self.rows:
            if b.rect.collidepoint(x, y):
                b.action()
                return
        n = self.seq.groove["steps"]
        for t, name in enumerate(TRACKS):
            row_y = self.grid_rect.y + t * self.row_h
            if row_y <= y < row_y + self.row_h:
                if 12 <= x < LABEL_W + 10:
                    self.seq.kit.hit(t, 0.9)
                    return
                if self.grid_rect.x <= x < self.grid_rect.right:
                    step = int((x - self.grid_rect.x) / (self.grid_rect.w / n))
                    row = self.seq.groove["grid"][name]
                    row[step] = CYCLE[row[step]]
                    self.seq.edited()
                    if row[step] and self.seq.state != "playing":
                        self.seq.kit.hit(t, [0, 0.45, 0.8, 1.0][row[step]])
                return

    # --- drawing --------------------------------------------------------------------------
    def control_label(self, b):
        s, g = self.seq, self.seq.groove
        return {"start": {"playing": "Stop", "waiting": "Waiting…", "ending": "Ending…"}.get(s.state, "Start"),
                "tempo": f"{g['tempo']} BPM · tap", "swing": f"Swing {int(g.get('swing', 0) * 100)}%",
                "kit": f"Kit: {g['kit']}", "level": level_label(s.level_mode),
                "vol": f"Drums {int(s.kit.level.value * 100)}%", "pattern": g["name"],
                "arrangement": g.get("arrangement", "Steady"), "steps": f"{g['steps']} steps"}.get(b.label, b.label)

    def draw(self, screen, now):
        g, pos = self.seq.groove, self.seq.position()
        spb = max(1, g["steps"] // g["beats"])
        for t, name in enumerate(TRACKS):
            y = self.grid_rect.y + t * self.row_h
            text(screen, label(g["kit"], name), (16, y + self.row_h // 2 - 12), self.fonts.font, FG)
            for i, v in enumerate(g["grid"][name]):
                r = self.cell_rect(t, i)
                col = CELL_COLOURS[v]
                if not v and (i // spb) % 2 == 1:
                    col = (40, 45, 55)
                if i == pos:
                    col = tuple(min(255, c + 60) for c in col)
                pygame.draw.rect(screen, col, r, border_radius=8)
        if pos >= 0:
            r = self.cell_rect(0, pos)
            pygame.draw.rect(screen, FG, (r.x, self.grid_rect.y, r.w, self.row_h * len(TRACKS)), 2, border_radius=8)
        for b in self.rows:
            active = (b.label == "start" and self.seq.state != "stopped")
            button(screen, self.fonts, b, self.control_label(b), active=active,
                   colour=(GREEN if self.seq.state == "playing" else WARM) if active else None)
        if self.message and now < self.message_until:
            text(screen, self.message, (self.w // 2, self.grid_rect.bottom + 2), self.fonts.small, WARM, centre=True)
        if self.picker:
            self.picker.draw(screen, self.fonts)

    # --- the strip under Play / Ambient ---------------------------------------------------
    def strip_buttons(self, y):
        specs = [("start", 120, self.seq.toggle), ("pattern", 210, self.pick_pattern),
                 ("level", 210, self.next_level), ("Fill", 90, self.fill),
                 ("−", 50, lambda: self.seq.kit.set_level(self.seq.kit.level.value - 0.1)),
                 ("vol", 140, lambda: None),
                 ("+", 50, lambda: self.seq.kit.set_level(self.seq.kit.level.value + 0.1))]
        out, x = [], 12
        for lbl, wd, act in specs:
            out.append(Button(lbl, (x, y + 6, wd, STRIP_H - 12), act))
            x += wd + 8
        return out

    def press_strip(self, x, y, strip_y):
        for b in self.strip_buttons(strip_y):
            if b.rect.collidepoint(x, y):
                b.action()
                return True
        return False

    def draw_strip(self, screen, strip_y):
        pygame.draw.rect(screen, (28, 31, 38), (0, strip_y, self.w, STRIP_H))
        bs = self.strip_buttons(strip_y)
        for b in bs:
            active = (b.label == "start" and self.seq.state != "stopped")
            lbl = "Drums" if b.label == "start" and self.seq.state == "stopped" else self.control_label(b)
            button(screen, self.fonts, b, lbl, active=active,
                   colour=(GREEN if self.seq.state == "playing" else WARM) if active else None)
        g, pos = self.seq.groove, self.seq.position()
        spb = max(1, g["steps"] // g["beats"])
        x0, cy = bs[-1].rect.right + 30, strip_y + STRIP_H // 2
        for b in range(g["beats"]):
            on = pos >= 0 and pos // spb == b
            pygame.draw.circle(screen, (WARM if b == 0 else ACCENT) if on else PANEL, (x0 + b * 34, cy), 12)
        hop = 0.0
        if pos >= 0:                                    # the ghost hops on every beat
            hop = max(0.0, 1 - (pos % spb) / max(1, spb)) * 10
        gx = x0 + g["beats"] * 34 + 30
        draw_floating(screen, gx, strip_y + 10 - hop, 48, "happy" if pos >= 0 else "calm", time.time(), bob=0)
        if self.seq.state == "waiting":
            text(screen, "drums start when you play", (gx + 40, cy - 10), self.fonts.small, DIM)
        if self.picker:
            self.picker.draw(screen, self.fonts)
