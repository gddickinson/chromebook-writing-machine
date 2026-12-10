"""Recording a performance to WAV, and a note looper that keeps time with the drums.

Recorder: pyo records the master output (everything you hear) to ~/music/recordings/synth-DATE.wav,
16-bit stereo (about 10 MB a minute), stopping by itself after MAX_MINUTES. Not in ~/writing, so the
git backups stay small.
Looper: records what your fingers play (notes, slides, releases), then plays it back round and round
while you play over it. Tap Loop to start recording, again to start the loop, again to clear it.
With the drums playing it starts at the current bar and its length is rounded to whole bars.
"""
import os, time

REC_DIR = os.path.expanduser("~/music/recordings")
MAX_MINUTES = 30


class Recorder:
    def __init__(self, engine):
        self.engine, self.path, self.started = engine, None, 0.0

    @property
    def on(self):
        return self.path is not None

    def toggle(self):
        return self.stop() if self.on else self.start()

    def start(self):
        os.makedirs(REC_DIR, exist_ok=True)
        self.path = os.path.join(REC_DIR, time.strftime("synth-%Y-%m-%d-%H%M%S.wav"))
        s = self.engine.server
        s.recordOptions(dur=-1, filename=self.path, fileformat=0, sampletype=0)
        s.recstart(self.path)
        self.started = time.time()
        return "Recording…"

    def stop(self):
        if not self.on:
            return ""
        self.engine.server.recstop()
        name, self.path = os.path.basename(self.path), None
        return f"Saved music/recordings/{name}"

    def elapsed(self):
        return time.time() - self.started if self.on else 0.0

    def tick(self):
        """Returns a message when the time limit stops the recording."""
        if self.on and self.elapsed() > MAX_MINUTES * 60:
            return self.stop() + f" (stopped after {MAX_MINUTES} minutes)"
        return ""


class Looper:
    MIN_GAP = 0.03                                  # seconds between recorded slides of one finger

    def __init__(self, engine):
        self.engine, self.state = engine, "empty"   # empty | recording | playing
        self.events, self.t0, self.length, self.play_from = [], 0.0, 0.0, 0.0
        self.held, self.next_i, self.cycle, self.last_move = {}, 0, -1, {}

    # --- timing from the drum machine ---------------------------------------------------------
    def bar(self):
        """(bar length in seconds, seconds since the bar started) if the drums are playing, else None."""
        seq = self.engine.drums
        pos = seq.position()
        if pos < 0:
            return None
        step = seq.clock.time
        return seq.groove["steps"] * step, pos * step

    # --- buttons --------------------------------------------------------------------------------
    def toggle(self, now):
        if self.state == "empty":
            b = self.bar()
            self.events, self.last_move = [], {}
            self.t0 = now - (b[1] if b else 0.0)
            self.state = "recording"
            return "Loop: recording. Tap Loop again to start it going round."
        if self.state == "recording":
            held = {e[2] for e in self.events if e[1] == "on"} - {e[2] for e in self.events if e[1] == "off"}
            length = now - self.t0
            b = self.bar()
            if b:
                length = max(1, round(length / b[0])) * b[0]
            for fid in held:                       # a finger still down: let go at the loop's end
                self.events.append((length - 0.01, "off", fid))
            if not any(e[1] == "on" for e in self.events) or length < 0.3:
                self.state = "empty"
                return "Loop: nothing played, so nothing to loop."
            self.events.sort(key=lambda e: e[0])
            self.length, self.play_from = length, self.t0 + length
            self.state, self.next_i, self.cycle = "playing", 0, -1
            return f"Loop: playing ({length:.1f} s). Tap Loop again to clear it."
        self.clear()
        return "Loop cleared"

    def load(self, events, length, now):
        """Play a ready-made loop (Mic mode's hummed tune): events (t, "on", id, hz, bright) / (t, "off", id)."""
        self.clear()
        self.events, self.length = sorted(events, key=lambda e: e[0]), length
        self.play_from, self.state, self.next_i, self.cycle = now, "playing", 0, -1

    def clear(self):
        for v in self.held.values():
            v.off()
        self.held, self.events, self.state = {}, [], "empty"

    # --- recording (called by ui.App for live fingers) -------------------------------------------
    def note(self, kind, fid, now, f=None, bright=None):
        if self.state != "recording":
            return
        if kind == "move":
            if now - self.last_move.get(fid, 0) < self.MIN_GAP:
                return
            self.last_move[fid] = now
        t = now - self.t0
        self.events.append((t, kind, fid) if f is None else (t, kind, fid, f, bright))

    # --- playback (called every frame) -----------------------------------------------------------
    def tick(self, now):
        if self.state != "playing" or now < self.play_from:
            return
        cycle, t = divmod(now - self.play_from, self.length)
        if cycle != self.cycle:                    # a new time round: finish the last one first
            if self.cycle >= 0:
                self._play_until(self.length)
            self.cycle, self.next_i = cycle, 0
        self._play_until(t)

    def _play_until(self, t):
        while self.next_i < len(self.events) and self.events[self.next_i][0] <= t:
            e = self.events[self.next_i]
            self.next_i += 1
            key = ("loop", e[2])
            if e[1] == "on":
                if key in self.held:
                    self.held.pop(key).off()
                v = self.engine.touch_on(e[3], e[4])
                if v is not None:
                    self.held[key] = v
            elif e[1] == "move" and key in self.held:
                self.held[key].move(e[3], e[4])
            elif e[1] == "off" and key in self.held:
                self.held.pop(key).off()

    def progress(self, now):
        if self.state == "playing" and now >= self.play_from:
            return ((now - self.play_from) % self.length) / self.length
        return 0.0
