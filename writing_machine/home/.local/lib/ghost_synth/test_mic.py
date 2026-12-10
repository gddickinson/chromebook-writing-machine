"""Tests for mic.py with made-up sounds (no microphone needed): python3 test_mic.py"""
import numpy as np

from mic import HOP, SR, WIN, ClapCounter, midi_of, note_name, segment_notes, snap, yin

rng = np.random.default_rng(0)


def voice(f, seconds, vibrato=0.0):
    """A hum-like tone: several harmonics, a little vibrato and breath noise."""
    t = np.arange(int(seconds * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + vibrato * np.sin(2 * np.pi * 5.5 * t))) / SR
    x = sum(a * np.sin(k * ph) for k, a in ((1, 1.0), (2, 0.6), (3, 0.35), (4, 0.2)))
    return 6000 * x / 2.2 + rng.normal(0, 200, len(t))


def test_yin():
    worst = 0.0
    for f in (82.4, 110, 146.8, 196, 261.6, 440, 659.3, 880):
        got, conf = yin(voice(f, 0.2)[:WIN])
        cents = 1200 * np.log2(got / f)
        worst = max(worst, abs(cents))
        assert conf > 0.8, (f, conf)
    assert worst < 5, worst
    assert yin(rng.normal(0, 300, WIN))[0] is None or yin(rng.normal(0, 300, WIN))[1] < 0.75
    print(f"pitch: 8 notes from 82 to 880 Hz, worst error {worst:.2f} cents")


def track_of(x):
    out = []
    for i in range(0, len(x) - WIN, HOP):
        f, conf = yin(x[i:i + WIN])
        out.append((i / SR, midi_of(f) if f and conf > 0.75 else None))
    return out


def test_hum():
    tune = [60, 62, 64, 60, 67]                         # C D E C G, with gaps and vibrato
    x = np.concatenate([np.concatenate([voice(440 * 2 ** ((m - 69) / 12), 0.35, 0.004), rng.normal(0, 150, int(0.08 * SR))])
                        for m in tune])
    notes = segment_notes(track_of(x))
    got = [int(round(m)) for _, _, m in notes]
    assert got == tune, got
    print("hum:", " ".join(note_name(m) for m in got), "durations", [round(d, 2) for _, d, _ in notes])


def test_snap():
    assert snap(61.3, [0, 2, 4, 7, 9], 0) in (60, 62)
    assert snap(66, [0, 2, 4, 7, 9], 0) == 67
    print("snap: ok")


def test_claps():
    c, t, found = ClapCounter(), 0.0, []
    hop_s = HOP / SR
    beat = 60 / 96
    for k in range(int(5 / hop_s)):
        t = k * hop_s
        loud = any(abs(t - (0.5 + i * beat)) < hop_s / 2 for i in range(6))
        if c.feed(t, 9000.0 if loud else abs(rng.normal(150, 30))):
            found.append(round(t, 2))
    assert len(found) == 6, found
    assert abs(c.bpm() - 96) <= 2, c.bpm()
    print("claps:", len(found), "found, tempo", c.bpm())


if __name__ == "__main__":
    test_yin(); test_hum(); test_snap(); test_claps()
    print("all mic tests passed")
