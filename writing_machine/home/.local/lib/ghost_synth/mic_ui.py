"""Mic mode: three things to do with the microphone (it is only on while this mode is showing).

Tuner       play or sing a note: its name, how many cents sharp or flat, and a needle.
Hum a tune  tap Listen, hum or sing (up to 15 s), tap Stop: the notes appear; Play them with the synth's sound,
            Snap them to the scale, move them up or down an octave, or Loop it (goes round in Play mode).
Clap tempo  clap steadily: the drums take your tempo.
"""
import math
import time

import pygame

import mic as M
from engine import SCALES, hz
from pygame_ghost import draw_floating
from widgets import ACCENT, BG, DIM, FG, GREEN, PANEL, RED, WARM, Button

TOOLS = ["Tuner", "Hum a tune", "Clap tempo"]
MAX_HUM = 15.0


class MicScreen:
    def __init__(self, app):
        self.app, self.engine = app, app.engine
        self.tool, self.mic = "Tuner", None
        self.hum_state, self.notes, self.snap, self.octave = "idle", [], False, 0
        self.listen_from, self.playing, self.claps, self.flash = 0.0, None, M.ClapCounter(), []
        self.mic_factory = M.Mic

    # --- the microphone ------------------------------------------------------------------------
    def open(self):
        if self.mic is None:
            self.mic = self.mic_factory()
            self.mic.on_hop = self.hop
            self.mic.start()

    def close(self):
        self.stop_playing()
        if self.mic:
            self.mic.stop()
            self.mic = None
        self.hum_state = "idle" if self.hum_state == "listening" else self.hum_state

    def hop(self, t, rms):                       # listening thread: claps
        if self.tool == "Clap tempo" and self.engine.drums.state != "playing" and self.claps.feed(t, rms):
            self.flash.append(t)

    # --- layout ----------------------------------------------------------------------------------------
    def buttons(self, area):
        b = [Button(name, (area.x + 20, area.y + 20 + i * 76, 220, 64), lambda n=name: self.set_tool(n), "tool")
             for i, name in enumerate(TOOLS)]
        x, y = area.x + 270, area.bottom - 80
        if self.tool == "Hum a tune":
            listening = self.hum_state == "listening"
            b.append(Button("■ Stop" if listening else "● Listen", (x, y, 170, 60), self.toggle_listen, "listen"))
            if self.notes and not listening:
                x += 190
                for label, width, fn in (("■ Stop" if self.playing else "▶ Play", 130, self.play_stop),
                                         ("Snap: on" if self.snap else "Snap: off", 150, self.toggle_snap),
                                         ("Octave −", 120, lambda: self.shift(-1)),
                                         ("Octave +", 120, lambda: self.shift(1)), ("Loop it", 130, self.loop_it)):
                    b.append(Button(label, (x, y, width, 60), fn))
                    x += width + 10
        elif self.tool == "Clap tempo":
            playing = self.engine.drums.state in ("playing", "waiting", "ending")
            b.append(Button("Stop drums" if playing else "Start drums", (x, y, 200, 60), self.drums))
        return b

    def set_tool(self, name):
        self.tool = name
        self.stop_playing()
        if self.hum_state == "listening":
            self.toggle_listen()

    # --- Hum a tune ----------------------------------------------------------------------------------
    def toggle_listen(self):
        if self.hum_state == "listening":
            self.finish_hum(time.time())
        else:
            self.stop_playing()
            self.hum_state, self.listen_from, self.notes = "listening", time.time(), []

    def finish_hum(self, now):
        pts = [p for p in self.mic.recent(now - self.listen_from + 0.1) if p[0] >= self.listen_from] if self.mic else []
        track = [(t - self.listen_from, M.midi_of(f) if f else None) for t, f, _, _ in pts]
        self.notes = M.segment_notes(track)
        self.hum_state = "done" if self.notes else "idle"
        if not self.notes:
            self.app.say("No notes heard. Hum a little louder, closer to the screen.")

    def tune(self):
        """The notes as they will play: (start, duration, midi), snapped and moved by octaves."""
        steps, root = SCALES[self.app.scale], self.app.root
        out = []
        for s, d, m in self.notes:
            n = M.snap(m, steps, root) if self.snap else int(round(m))
            out.append((s, d, n + 12 * self.octave))
        return out

    def toggle_snap(self):
        self.snap = not self.snap

    def shift(self, k):
        self.octave = max(-2, min(2, self.octave + k))
        self.app.say(f"Octave {self.octave:+d}" if self.octave else "Octave as sung")

    def play(self):
        self.stop_playing()
        self.playing = {"t0": time.time(), "next": 0, "held": [], "tune": self.tune()}

    def play_stop(self):
        self.stop_playing() if self.playing else self.play()

    def stop_playing(self):
        if self.playing:
            for v, _ in self.playing["held"]:
                v.off()
        self.playing = None

    def loop_it(self):
        tune = self.tune()
        events = []
        for i, (s, d, n) in enumerate(tune):
            events += [(s, "on", ("hum", i), hz(n), 0.6), (s + d * 0.92, "off", ("hum", i))]
        length = tune[-1][0] + tune[-1][1] + 0.3
        self.app.set_mode("Play")
        self.app.looper.load(events, length, time.time())
        self.app.say("Your tune goes round: play along with it. Tap Loop to clear it.")

    # --- Clap tempo ------------------------------------------------------------------------------------
    def drums(self):
        seq = self.engine.drums
        if seq.state in ("playing", "waiting", "ending"):
            seq.stop()
        else:
            seq.start()
            if seq.state == "waiting":
                seq.note()

    # --- every frame -----------------------------------------------------------------------------------
    def tick(self, now):
        if self.hum_state == "listening" and now - self.listen_from > MAX_HUM:
            self.finish_hum(now)
        bpm = self.claps.bpm()
        if self.tool == "Clap tempo" and bpm and bpm != self.engine.drums.groove["tempo"] and len(self.claps.claps) >= 3:
            self.engine.drums.set_tempo(bpm)
        p = self.playing
        if p:
            t = now - p["t0"]
            while p["next"] < len(p["tune"]) and p["tune"][p["next"]][0] <= t:
                s, d, n = p["tune"][p["next"]]
                v = self.engine.touch_on(hz(n), 0.6)
                if v is not None:
                    p["held"].append((v, s + d * 0.92))
                p["next"] += 1
            for v, end in [h for h in p["held"] if h[1] <= t]:
                v.off()
            p["held"] = [h for h in p["held"] if h[1] > t]
            if p["next"] >= len(p["tune"]) and not p["held"]:
                self.playing = None

    # --- drawing -----------------------------------------------------------------------------------------
    def draw(self, s, area, now):
        f = self.app
        x0 = area.x + 270
        view = pygame.Rect(x0, area.y + 20, area.right - x0 - 20, area.h - 120)
        {"Tuner": self.draw_tuner, "Hum a tune": self.draw_hum, "Clap tempo": self.draw_claps}[self.tool](s, view, now)
        for b in self.buttons(area):
            if b.group == "listen" and self.hum_state == "listening":
                pygame.draw.rect(s, RED, b.rect, border_radius=10)
                f.text(b.label, b.rect.center, colour=BG, centre=True)
            else:
                f.draw_button(b, b.group == "tool" and b.label == self.tool)
        on = self.mic is not None and not self.mic.error
        level = min(1.0, (self.mic.level if self.mic else 0) / 8000)
        y = area.bottom - 30
        pygame.draw.circle(s, RED if on else DIM, (area.x + 34, y), 8)
        f.text("Microphone on" if on else (self.mic.error if self.mic and self.mic.error else "Microphone off"),
               (area.x + 50, y - 11), f.small, FG if on else DIM)
        pygame.draw.rect(s, PANEL, (area.x + 20, y - 46, 220, 10), border_radius=5)
        pygame.draw.rect(s, GREEN, (area.x + 20, y - 46, int(220 * level), 10), border_radius=5)

    def steady_pitch(self):
        pts = [p for p in (self.mic.recent(0.35) if self.mic else []) if p[1]]
        if len(pts) < 3:
            return None
        return sorted(p[1] for p in pts)[len(pts) // 2]

    def draw_tuner(self, s, v, now):
        f = self.app
        freq = self.steady_pitch()
        if freq is None:
            f.text("Play or sing a note…", (v.centerx, v.centery - 40), f.big, DIM, centre=True)
            draw_floating(s, v.centerx - 45, v.y + 20, 90, "calm", now, alpha=140)
            return
        m = M.midi_of(freq)
        cents = (m - round(m)) * 100
        good = abs(cents) < 5
        big = pygame.font.SysFont("Inter,DejaVu Sans", 120, bold=True)
        img = big.render(M.note_name(m), True, GREEN if good else FG)
        s.blit(img, img.get_rect(center=(v.centerx, v.y + 120)))
        f.text(f"{freq:.1f} Hz", (v.centerx, v.y + 200), f.font, DIM, centre=True)
        gw, gy = min(700, v.w - 40), v.y + 270                       # the gauge: -50 to +50 cents
        gx = v.centerx - gw // 2
        pygame.draw.rect(s, PANEL, (gx, gy, gw, 16), border_radius=8)
        pygame.draw.rect(s, (60, 90, 60), (v.centerx - gw // 20, gy, gw // 10, 16), border_radius=8)
        nx = v.centerx + int(cents / 50 * gw / 2)
        pygame.draw.rect(s, GREEN if good else WARM, (nx - 4, gy - 14, 8, 44), border_radius=4)
        for c in (-50, -25, 0, 25, 50):
            f.text(f"{c:+d}" if c else "0", (v.centerx + c / 50 * gw / 2, gy + 44), f.small, DIM, centre=True)
        say = "In tune!" if good else (f"{abs(cents):.0f} cents flat: tune up" if cents < 0 else
                                       f"{cents:.0f} cents sharp: tune down")
        f.text(say, (v.centerx, gy + 90), f.big, GREEN if good else WARM, centre=True)
        draw_floating(s, v.right - 110, v.y + 10, 90, "happy" if good else "surprised", now, alpha=160)

    def draw_hum(self, s, v, now):
        f = self.app
        if self.hum_state == "listening":
            left = MAX_HUM - (now - self.listen_from)
            f.text(f"Listening… hum or sing your tune ({left:.0f} s left)", (v.x, v.y), f.big, RED)
            pts = [p for p in self.mic.recent(now - self.listen_from) if p[0] >= self.listen_from] if self.mic else []
            track = [(p[0] - self.listen_from, M.midi_of(p[1])) for p in pts if p[1]]
            self.roll(s, v, [(t, 0.03, m) for t, m in track], MAX_HUM, live=True)
        elif self.notes:
            tune = self.tune()
            names = " ".join(M.note_name(n) for _, _, n in tune)
            f.text(f"{len(tune)} notes: {names}"[:90], (v.x, v.y), f.font, FG)
            span = max(2.0, tune[-1][0] + tune[-1][1])
            t = now - self.playing["t0"] if self.playing else None
            self.roll(s, v, tune, span, cursor=t)
        else:
            f.text("Tap ● Listen, hum or sing a short tune, then tap Stop.", (v.x, v.y), f.font, FG)
            f.text("The synth learns your notes: play them back, snap them to the scale, or loop them.",
                   (v.x, v.y + 34), f.small, DIM)
            draw_floating(s, v.centerx - 45, v.centery - 40, 90, "happy", now, alpha=140)

    def roll(self, s, v, notes, span, live=False, cursor=None):
        """A piano roll: time across, pitch up."""
        box = pygame.Rect(v.x, v.y + 50, v.w, v.h - 60)
        pygame.draw.rect(s, (26, 29, 36), box, border_radius=10)
        if not notes:
            return
        lo, hi = min(n[2] for n in notes) - 2, max(n[2] for n in notes) + 2
        hi = max(hi, lo + 8)
        def y_of(m): return box.bottom - 10 - (m - lo) / (hi - lo) * (box.h - 20)
        for m in range(int(math.ceil(lo)), int(hi) + 1):
            if m % 12 == 0:
                pygame.draw.line(s, (44, 50, 62), (box.x, y_of(m)), (box.right, y_of(m)))
                self.app.text(M.note_name(m), (box.x + 6, y_of(m) - 18), self.app.small, DIM)
        for start, dur, m in notes:
            x = box.x + 40 + start / span * (box.w - 60)
            w = max(4, dur / span * (box.w - 60))
            r = pygame.Rect(int(x), int(y_of(m) - 7), int(w), 14)
            pygame.draw.rect(s, RED if live else ACCENT, r, border_radius=6)
            if not live and w > 30:
                self.app.text(M.note_name(m), (r.x + 4, r.y - 22), self.app.small, FG)
        if cursor is not None:
            cx = box.x + 40 + cursor / span * (box.w - 60)
            pygame.draw.line(s, WARM, (cx, box.y), (cx, box.bottom), 2)

    def draw_claps(self, s, v, now):
        f = self.app
        seq = self.engine.drums
        if seq.state == "playing":
            f.text(f"Drums playing at {seq.groove['tempo']} BPM.", (v.x, v.y), f.big, FG)
            f.text("Stop the drums to clap a new tempo (they would hear themselves).", (v.x, v.y + 44), f.font, DIM)
        else:
            bpm = self.claps.bpm()
            f.text("Clap steadily, 4 times or more." if not bpm else f"Tempo: {bpm} BPM", (v.x, v.y), f.big,
                   GREEN if bpm else FG)
            f.text("The drums take your tempo. Start them when you are ready.", (v.x, v.y + 44), f.font, DIM)
        recent = [t for t in self.flash if now - t < 6]
        for i, t in enumerate(recent[-8:]):
            age = now - t
            r = int(26 + 30 * max(0, 0.4 - age))
            pygame.draw.circle(s, WARM if age < 0.3 else (90, 80, 60), (v.x + 50 + i * 90, v.y + 170), r)
        draw_floating(s, v.right - 120, v.y + 110, 90, "happy" if recent and now - recent[-1] < 0.3 else "calm",
                      now, alpha=150)
