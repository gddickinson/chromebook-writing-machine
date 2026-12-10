"""The microphone for Mic mode: listening (arecord in a thread), pitch (YIN), notes from humming, and claps.

Mic(...).start() switches the capture on (amixer, PCH card) and reads 22 050 Hz mono in 512-sample hops;
stop() ends it and puts the capture switch back as it was, so the microphone is only live in Mic mode.
Pure functions (yin, segment_notes, snap, ClapCounter) are tested with made-up sounds in test_mic.py.
"""
import collections
import math
import re
import subprocess
import threading
import time

import numpy as np

SR, HOP, WIN = 22050, 512, 2048
DEVICE = "plughw:CARD=PCH,DEV=0"
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


# --- pitch ----------------------------------------------------------------------------------------------
def yin(x, sr=SR, fmin=60.0, fmax=1100.0, threshold=0.15):
    """Fundamental frequency of a short sound (de Cheveigné & Kawahara's YIN). Returns (hz or None, confidence)."""
    x = np.asarray(x, np.float64)
    x = x - x.mean()
    W = len(x) // 2
    tmin, tmax = int(sr / fmax), min(W, int(sr / fmin))
    seg = x[:W + tmax]
    acf = np.correlate(seg, seg[:W], mode="valid")[:tmax + 1]
    sq = np.concatenate([[0.0], np.cumsum(seg ** 2)])
    e0 = sq[W]
    et = sq[np.arange(tmax + 1) + W] - sq[np.arange(tmax + 1)]
    d = e0 + et - 2 * acf
    d[0] = 0
    cum = np.cumsum(d[1:])
    dn = np.ones_like(d)
    dn[1:] = d[1:] * np.arange(1, tmax + 1) / np.maximum(cum, 1e-12)
    below = np.nonzero(dn[tmin:tmax] < threshold)[0]
    if len(below) == 0:
        return None, 0.0
    t = tmin + below[0]
    while t + 1 < tmax and dn[t + 1] < dn[t]:
        t += 1
    if 1 <= t < tmax:                                    # parabolic interpolation between samples
        a, b, c = dn[t - 1], dn[t], dn[t + 1]
        den = a - 2 * b + c
        shift = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
    else:
        shift = 0.0
    return sr / (t + shift), float(1 - dn[t])


def midi_of(f):
    return 69 + 12 * math.log2(f / 440.0)


def note_name(m):
    m = int(round(m))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def snap(m, steps, root):
    """Nearest note of the scale (steps from root, any octave)."""
    best = min((abs(m - (o * 12 + root + s)), o * 12 + root + s) for o in range(-1, 11) for s in steps)
    return best[1]


def segment_notes(track, hop_s=HOP / SR, min_s=0.09):
    """track: list of (time, midi or None). Returns notes [(start, duration, midi)]: a new note starts after
    silence or a jump of over 0.8 semitone; notes shorter than min_s are dropped (wobbles, consonants)."""
    notes, cur = [], []

    def close():
        if cur and (cur[-1][0] - cur[0][0] + hop_s) >= min_s:
            ms = [m for _, m in cur]
            notes.append((cur[0][0], cur[-1][0] - cur[0][0] + hop_s, float(np.median(ms))))
    for t, m in track:
        if m is None:
            close(); cur = []
            continue
        if cur and abs(m - np.median([x for _, x in cur[-5:]])) > 0.8:
            close(); cur = []
        cur.append((t, m))
    close()
    return notes


class ClapCounter:
    """Claps are short loud bursts: a hop much louder than the room's recent level. After 3 or more claps
    with steady gaps, bpm() gives the tempo (folded into 60-180)."""
    def __init__(self):
        self.recent, self.claps, self.last = collections.deque(maxlen=40), [], -1.0

    def feed(self, t, rms):
        floor = np.median(self.recent) if len(self.recent) >= 8 else rms
        self.recent.append(rms)
        if rms > max(6 * floor, 900) and t - self.last > 0.18:
            self.last = t
            self.claps = [c for c in self.claps if t - c < 2.6 * 4] + [t]
            if len(self.claps) >= 2 and self.claps[-1] - self.claps[-2] > 2.6:
                self.claps = [t]                                  # a long pause starts again
            return True
        return False

    def bpm(self):
        if len(self.claps) < 3:
            return None
        gaps = np.diff(self.claps[-8:])
        b = 60.0 / float(np.median(gaps))
        while b < 60:
            b *= 2
        while b > 180:
            b /= 2
        return round(b)


# --- listening -------------------------------------------------------------------------------------------
def _amixer(*args):
    try:
        return subprocess.run(["amixer", "-c", "PCH", *args], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


class Mic:
    def __init__(self):
        self.lock = threading.Lock()
        self.track = collections.deque(maxlen=int(20 * SR / HOP))   # (time, hz or None, confidence, rms)
        self.level, self.error, self.proc, self.running = 0.0, None, None, False
        self.floor = collections.deque(maxlen=int(3 * SR / HOP))
        self.on_hop = None                  # optional callback(time, rms) from the listening thread (claps)

    def start(self):
        old = _amixer("sget", "Capture")
        self.was_on = "[on]" in old
        m = re.search(r"Capture (\d+) \[", old)
        self.was_level = m.group(1) if m else None
        _amixer("sset", "Capture", "40", "cap")
        _amixer("sset", "Internal Mic Boost", "1")
        try:
            self.proc = subprocess.Popen(["arecord", "-q", "-D", DEVICE, "-f", "S16_LE", "-r", str(SR), "-c", "1",
                                          "-t", "raw"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.error = "Could not open the microphone."
            return self
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        buf = np.zeros(WIN, np.float64)
        while self.running:
            raw = self.proc.stdout.read(HOP * 2)
            if not raw or len(raw) < HOP * 2:
                self.error = "The microphone stopped."
                break
            hop = np.frombuffer(raw, np.int16).astype(np.float64)
            buf = np.concatenate([buf[HOP:], hop])
            rms = float(np.sqrt(np.mean(hop ** 2)))
            now = time.time()
            self.floor.append(rms)
            gate = max(3 * float(np.percentile(self.floor, 20)), 120.0)
            f, conf = yin(buf) if rms > gate else (None, 0.0)
            if f is not None and conf < 0.75:
                f = None
            with self.lock:
                self.track.append((now, f, conf, rms))
                self.level = rms
            if self.on_hop:
                self.on_hop(now, rms)

    def recent(self, seconds):
        cut = time.time() - seconds
        with self.lock:
            return [p for p in self.track if p[0] >= cut]

    def latest(self):
        with self.lock:
            return self.track[-1] if self.track else None

    def stop(self):
        self.running = False
        if self.proc:
            self.proc.terminate()
            self.proc = None
        if self.was_level is not None:
            _amixer("sset", "Capture", self.was_level)
        _amixer("sset", "Capture", "cap" if self.was_on else "nocap")
