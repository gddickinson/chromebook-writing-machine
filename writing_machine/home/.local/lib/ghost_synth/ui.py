"""Ghost Synth screen: a touch surface (Play), generative soundscapes (Ambient) and a drum machine (Drums).

Play: each finger (up to 4) is a voice; left-right = pitch locked to the scale, up-down = brightness.
Ambient: pick a scene; touch anywhere to ring bells over it; sleep timer fades everything out.
Drums: see drum_ui.py; a drum strip under Play and Ambient runs them while you perform, and your
notes feed the drums' Auto level. The touchpad/mouse plays one voice too.
Record / Loop buttons (top-left of the playing area): see recorder.py. Mic: see mic_ui.py (microphone on only there).
Keys: Esc = back (closes a pop-up, Drums or Mic -> Play, then quits), Space = drums start/stop.
"""
import math, random, time

import pygame

from drum_ui import STRIP_H, DrumScreen
from mic_ui import MicScreen
from recorder import Looper, Recorder
import sysvol
from engine import SCALES, SOUNDS, hz, note_in_scale
from scenes import SCENES, Scene
from pygame_ghost import draw_floating
from widgets import ACCENT, BG, DIM, FG, PANEL, Button, Fonts
NOTE_COLOURS = [(97, 175, 239), (198, 120, 221), (152, 195, 121), (229, 192, 123), (224, 108, 117), (86, 182, 194)]
ROOTS = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
SLEEP_CHOICES = [0, 15, 30, 60]
DENSITIES = [("Calm", 0.6), ("Gentle", 1.0), ("Busy", 1.8)]
BAR_H = 64


class App:
    def __init__(self, engine, screen):
        self.engine, self.screen = engine, screen
        self.w, self.h = screen.get_size()
        self.fonts = Fonts()
        self.font, self.big, self.small = self.fonts.font, self.fonts.big, self.fonts.small
        self.drum = DrumScreen(engine.drums, (self.w, self.h), self.fonts, BAR_H)
        self.mode, self.scale, self.root, self.octaves = "Play", "Pentatonic", 0, 3
        self.sound = "Pad"
        self.sysvol, self.vol_checked = sysvol.get(), 0.0      # system volume: shared with the keyboard keys
        self.scene, self.scene_name, self.density = None, None, 1
        self.sleep_i, self.sleep_at, self.stopping_at = 0, None, None
        self.fingers = {}          # id -> (voice, x, y, colour)
        self.sparks = []           # [x, y, radius, alpha, colour]
        self.rec, self.looper = Recorder(engine), Looper(engine)
        self.note_text, self.note_until = "", 0.0
        self.micscreen = MicScreen(self)
        self.running = True
        self.layout()

    # --- layout -------------------------------------------------------------
    def layout(self):
        b, x, y, h = [], 12, 10, BAR_H - 20
        def add(label, width, action, group=None):
            nonlocal x
            b.append(Button(label, (x, y, width, h), action, group))
            x += width + 8
        add("Play", 90, lambda: self.set_mode("Play"), "mode")
        add("Ambient", 120, lambda: self.set_mode("Ambient"), "mode")
        add("Drums", 100, lambda: self.set_mode("Drums"), "mode")
        add("Mic", 76, lambda: self.set_mode("Mic"), "mode")
        x += 12
        for s in SOUNDS:
            add(s, 80, lambda s=s: self.set_sound(s), "sound")
        x += 12
        add("scale", 150, self.next_scale)
        add("key", 80, self.next_root)
        add("−", 44, lambda: self.set_vol(-6))
        add("vol", 104, self.toggle_mute)
        add("+", 44, lambda: self.set_vol(+6))
        b.append(Button("Quit", (self.w - 88, y, 76, h), self.quit))
        self.bar = b
        # ambient controls along the bottom
        self.amb, bw, by = [], 150, self.h - 76
        names = list(SCENES) + ["Off"]
        for i, n in enumerate(names):
            self.amb.append(Button(n, (12 + i * (bw + 8), by, bw, 60), lambda n=n: self.set_scene(n), "scene"))
        rx = self.w - 12
        for label, action in [("sleep", self.next_sleep), ("density", self.next_density)]:
            rx -= 170
            self.amb.append(Button(label, (rx, by, 162, 60), action))
        below = STRIP_H + (90 if self.mode == "Ambient" else 0)
        self.pad = pygame.Rect(0, BAR_H, self.w, self.h - BAR_H - below)
        self.strip_y = self.pad.bottom
        y = self.pad.y + 10                       # Record and Loop: top-left of the playing area
        self.tools = [Button("rec", (14, y, 150, 48), lambda: self.say(self.rec.toggle()))] if self.mode != "Mic" else []
        if self.mode == "Play":
            self.tools.append(Button("loop", (172, y, 150, 48), lambda: self.say(self.looper.toggle(time.time()))))

    def set_mode(self, m):
        self.mode = m
        self.micscreen.open() if m == "Mic" else self.micscreen.close()
        if m != "Play":
            self.looper.clear()
        self.layout()

    def say(self, text):
        self.note_text, self.note_until = text, time.time() + 4

    def set_sound(self, s):
        self.sound = s
        self.engine.set_sound(s)

    def next_scale(self):
        names = list(SCALES)
        self.scale = names[(names.index(self.scale) + 1) % len(names)]

    def next_root(self):
        self.root = (self.root + 1) % 12

    def set_vol(self, step):
        sysvol.change(step)
        self.sysvol = sysvol.get()

    def toggle_mute(self):
        sysvol.toggle_mute()
        self.sysvol = sysvol.get()

    def set_scene(self, name):
        if self.scene:
            self.scene.stop()
        self.scene, self.scene_name = None, None
        self.engine.fade_in()
        self.stopping_at = None
        if name != "Off":
            self.scene = Scene(self.engine, name, DENSITIES[self.density][1], on_note=self.scene_note)
            self.scene_name = name
            self.arm_sleep()

    def next_sleep(self):
        self.sleep_i = (self.sleep_i + 1) % len(SLEEP_CHOICES)
        self.arm_sleep()

    def arm_sleep(self):
        m = SLEEP_CHOICES[self.sleep_i]
        self.sleep_at = time.time() + 60 * m if m else None

    def next_density(self):
        self.density = (self.density + 1) % len(DENSITIES)
        if self.scene:
            self.scene.density = DENSITIES[self.density][1]

    def quit(self):
        self.running = False

    # --- notes --------------------------------------------------------------
    def base(self):
        return 36 + self.root + (12 if self.octaves < 3 else 0)

    def pos_to_note(self, x):
        return note_in_scale((x - self.pad.x) / self.pad.w, self.base(), self.scale, self.octaves)

    def colour(self, note):
        return NOTE_COLOURS[note % len(NOTE_COLOURS)]

    def scene_note(self, note, pos):
        x = self.pad.x + pos * self.pad.w
        y = self.pad.y + random.uniform(0.15, 0.85) * self.pad.h
        self.sparks.append([x, y, 10, 255, self.colour(note)])

    def press(self, fid, x, y):
        if self.drum.picker:
            self.drum.press(x, y)
            return
        for btn in self.bar + (self.amb if self.mode == "Ambient" else []) + (self.tools if self.mode != "Drums" else []):
            if btn.rect.collidepoint(x, y):
                btn.action()
                return
        if self.mode == "Drums":
            self.drum.press(x, y)
            return
        if self.strip_y <= y < self.strip_y + STRIP_H:
            self.drum.press_strip(x, y, self.strip_y)
            return
        if self.mode == "Mic":
            for btn in self.micscreen.buttons(self.pad):
                if btn.rect.collidepoint(x, y):
                    btn.action()
                    return
            return
        if not self.pad.collidepoint(x, y):
            return
        self.engine.drums.note()
        note = self.pos_to_note(x)
        bright = 1 - (y - self.pad.y) / self.pad.h
        if self.mode == "Ambient":
            self.engine.bell(hz(note + 12), amp=0.12, ratio=SCENES.get(self.scene_name or "Night")["bell"][0])
            self.sparks.append([x, y, 14, 255, self.colour(note)])
            return
        voice = self.engine.touch_on(hz(note), bright)
        if voice is not None:
            self.fingers[fid] = [voice, x, y, self.colour(note)]
            self.looper.note("on", fid, time.time(), hz(note), bright)

    def drag(self, fid, x, y):
        f = self.fingers.get(fid)
        if not f:
            return
        y = max(self.pad.y, min(self.pad.bottom, y))
        note = self.pos_to_note(x)
        f[0].move(hz(note), 1 - (y - self.pad.y) / self.pad.h)
        self.looper.note("move", fid, time.time(), hz(note), 1 - (y - self.pad.y) / self.pad.h)
        f[1], f[2], f[3] = x, y, self.colour(note)
        if random.random() < 0.35:
            self.sparks.append([x, y, 6, 160, f[3]])

    def release(self, fid):
        f = self.fingers.pop(fid, None)
        if f:
            f[0].off()
            self.looper.note("off", fid, time.time())

    # --- drawing ------------------------------------------------------------
    def text(self, s, pos, font=None, colour=FG, centre=False):
        img = (font or self.font).render(s, True, colour)
        r = img.get_rect(center=pos) if centre else img.get_rect(topleft=pos)
        self.screen.blit(img, r)

    def draw_button(self, b, active=False):
        pygame.draw.rect(self.screen, ACCENT if active else PANEL, b.rect, border_radius=10)
        label = b.label
        if label == "scale":
            label = self.scale
        elif label == "key":
            label = ROOTS[self.root]
        elif label == "sleep":
            m = SLEEP_CHOICES[self.sleep_i]
            label = f"Sleep: {m} min" if m else "Sleep: off"
        elif label == "vol":
            pct, muted = self.sysvol
            label = "Muted" if muted else f"Vol {pct}%" if pct is not None else "Vol ?"
            if muted:
                pygame.draw.rect(self.screen, (229, 192, 123), b.rect, border_radius=10)
                self.text(label, b.rect.center, colour=BG, centre=True)
                return
        elif label == "rec":
            if self.rec.on:
                pygame.draw.rect(self.screen, (224, 108, 117), b.rect, border_radius=10)
                t = int(self.rec.elapsed())
                self.text(f"● Stop {t // 60}:{t % 60:02d}", b.rect.center, colour=BG, centre=True)
                return
            label = "● Record"
        elif label == "loop":
            lp = self.looper
            if lp.state != "empty":
                colour = (224, 108, 117) if lp.state == "recording" else (152, 195, 121)
                pygame.draw.rect(self.screen, colour, b.rect, border_radius=10)
                if lp.state == "playing":                 # a bar fills up as the loop goes round
                    done = int((b.rect.w - 16) * lp.progress(time.time()))
                    pygame.draw.rect(self.screen, BG, (b.rect.x + 8, b.rect.bottom - 9, done, 4))
                self.text("Loop: rec" if lp.state == "recording" else "Loop: on", b.rect.center, colour=BG, centre=True)
                return
            label = "↻ Loop"
        elif label == "density":
            label = DENSITIES[self.density][0]
        self.text(label, b.rect.center, colour=BG if active else FG, centre=True)

    def draw(self):
        s = self.screen
        s.fill(BG)
        if self.mode == "Drums":
            self.draw_bar()
            self.drum.draw(s, time.time())
            pygame.display.flip()
            return
        now = time.time()
        if self.mode == "Mic":
            self.micscreen.draw(s, self.pad, now)
            self.draw_bar()
            self.drum.draw_strip(s, self.strip_y)
            self.draw_toast(now)
            pygame.display.flip()
            return
        # scale lines on the surface
        steps = SCALES[self.scale]
        n = len(steps) * self.octaves + 1
        for i in range(n):
            x = self.pad.x + (i + 0.5) * self.pad.w / n
            col = (60, 66, 80) if i % len(steps) == 0 else (34, 38, 46)
            pygame.draw.line(s, col, (x, self.pad.y), (x, self.pad.bottom), 3 if i % len(steps) == 0 else 1)
        if self.mode == "Play":
            mood = "happy" if self.fingers else "calm"
            draw_floating(s, self.w - 70, self.pad.bottom - 120, 80, mood, now, alpha=110)
            self.text("brighter ↑", (self.w - 130, self.pad.y + 8), self.small, DIM)
            self.text("pitch →", (14, self.pad.bottom - 28), self.small, DIM)
        else:
            span = self.w + 240                                      # a ghost drifts across, slowly
            gx = (now * 14) % span - 120
            gy = self.pad.y + self.pad.h * 0.45 + 30 * math.sin(now * 0.35)
            draw_floating(s, gx, gy, 90, "sleepy" if self.sleep_at else "calm", now, alpha=120, bob=8)
            msg = f"{self.scene_name} — touch to add notes" if self.scene_name else "Choose a scene below"
            self.text(msg, (self.w // 2, self.pad.y + 40), self.big, DIM, centre=True)
        for sp in self.sparks:
            surf = pygame.Surface((sp[2] * 2, sp[2] * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, sp[4] + (int(sp[3]),), (sp[2], sp[2]), sp[2], 3)
            s.blit(surf, (sp[0] - sp[2], sp[1] - sp[2]))
        for _, x, y, col in self.fingers.values():
            pygame.draw.circle(s, col, (int(x), int(y)), 34)
            pygame.draw.circle(s, FG, (int(x), int(y)), 34, 3)
        self.draw_bar()
        if self.mode == "Ambient":
            for b in self.amb:
                self.draw_button(b, b.group == "scene" and (b.label == self.scene_name or
                                                            (b.label == "Off" and not self.scene_name)))
        self.drum.draw_strip(s, self.strip_y)
        for b in self.tools:
            self.draw_button(b)
        self.draw_toast(now)
        pygame.display.flip()

    def draw_toast(self, now):
        if now < self.note_until:
            img = self.font.render(self.note_text, True, FG)
            box = img.get_rect(midtop=(self.w // 2, self.pad.y + 70)).inflate(30, 16)
            pygame.draw.rect(self.screen, PANEL, box, border_radius=10)
            self.screen.blit(img, img.get_rect(center=box.center))

    def draw_bar(self):
        s = self.screen
        pygame.draw.rect(s, (28, 31, 38), (0, 0, self.w, BAR_H))
        for b in self.bar:
            active = (b.group == "mode" and b.label == self.mode) or (b.group == "sound" and b.label == self.sound)
            self.draw_button(b, active)


    def tick(self, now):
        for sp in self.sparks:
            sp[2] += 1.6
            sp[3] -= 4
        self.sparks = [sp for sp in self.sparks if sp[3] > 0][-120:]
        self.engine.drums.fingers = len(self.fingers)
        self.looper.tick(now)
        if self.mode == "Mic":
            self.micscreen.tick(now)
        msg = self.rec.tick()
        if msg:
            self.say(msg)
        if now - self.vol_checked > 0.5:               # follow the keyboard's volume and mute keys
            self.sysvol, self.vol_checked = sysvol.get(), now
        if self.scene:
            self.scene.update(now)
        if self.sleep_at and now >= self.sleep_at:
            self.engine.fade_out(30)
            self.sleep_at, self.stopping_at = None, now + 32
        if self.stopping_at and now >= self.stopping_at:
            self.set_scene("Off")
            self.sleep_i = 0

    # --- events -------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.drum.picker:
                self.drum.picker = None
            elif self.mode in ("Drums", "Mic"):
                self.set_mode("Play")
            else:
                self.running = False
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            self.engine.drums.toggle()
        elif e.type == pygame.FINGERDOWN:
            self.press(("f", e.finger_id), e.x * self.w, e.y * self.h)
        elif e.type == pygame.FINGERMOTION:
            self.drag(("f", e.finger_id), e.x * self.w, e.y * self.h)
        elif e.type == pygame.FINGERUP:
            self.release(("f", e.finger_id))
        elif e.type == pygame.MOUSEBUTTONDOWN and not getattr(e, "touch", False) and e.button == 1:
            self.press("mouse", *e.pos)
        elif e.type == pygame.MOUSEMOTION and not getattr(e, "touch", False) and e.buttons[0]:
            self.drag("mouse", *e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and not getattr(e, "touch", False) and e.button == 1:
            self.release("mouse")

    def run(self, clock):
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.tick(time.time())
            self.draw()
            clock.tick(40)
        self.micscreen.close()                    # microphone off
        self.rec.stop()                           # a recording in progress is kept
        self.looper.clear()
