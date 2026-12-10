"""Synthesised drum kit for Ghost Synth (pyo): 8 drum tracks, sample-accurate.

Each track (DrumVoice) mixes three parts, each with its own envelope:
  tone  - a sine whose pitch sweeps down (kicks, toms, the body of a snare)
  noise - filtered noise (snares, claps, shakers, brushes)
  metal - six square waves at inharmonic ratios, high-passed (hi-hats, cowbells, tambourine)
A track is struck by a trigger signal; the velocity is sampled at that moment (SampHold), so a
hit keeps ringing after its step. The sequencer drives `trig`/`vel` per track; `DrumKit.hit()`
plays one by hand. Kit settings come from kits.py and change without clicks.
"""
import math

from pyo import (Biquad, ButHP, ButLP, Compress, DataTable, Degrade, Freeverb, LFO, Mix, Noise, SampHold,
                 Sig, Sine, SigTo, Trig, TrigEnv)

from kits import KITS, TRACKS, METAL_TRACKS

TABLE = 4096


def decay_table(curve=6.0):
    """Fast attack (first ~0.5%), then an exponential fall to silence."""
    a = 20
    vals = [i / a for i in range(a)] + [math.exp(-curve * i / (TABLE - a)) * (1 - i / (TABLE - a))
                                         for i in range(TABLE - a)]
    return DataTable(TABLE, init=vals)


def clap_table():
    """Three quick bursts, then a tail: a hand clap."""
    vals = []
    for i in range(TABLE):
        t = i / TABLE
        burst = max(0.0, 1 - ((t % 0.06) / 0.03)) if t < 0.18 else 0.0
        tail = math.exp(-9 * max(0.0, t - 0.18)) if t >= 0.18 else 0.0
        vals.append(min(1.0, burst + tail))
    return DataTable(TABLE, init=vals)


class DrumVoice:
    def __init__(self, name, trig, vel, tables):
        self.name = name
        self.manual_trig, self.manual_vel = Trig(), Sig(0)
        self.trig = trig + self.manual_trig
        hold = SampHold(vel + self.manual_vel * self.manual_trig, self.trig, 1.0)
        exp, fast = tables["exp"], tables["fast"]
        self.tables = tables
        # tone
        self.t_amp, self.t_freq, self.t_sweep = Sig(0), Sig(60), Sig(0)
        self.t_env = TrigEnv(self.trig, exp, dur=0.3, mul=hold * self.t_amp)
        self.p_env = TrigEnv(self.trig, fast, dur=0.05, mul=self.t_sweep)
        tone = Sine(self.t_freq * (1 + self.p_env), mul=self.t_env)
        # noise
        self.n_amp = Sig(0)
        self.n_env = TrigEnv(self.trig, exp, dur=0.2, mul=hold * self.n_amp)
        self.n_filter = Biquad(Noise(), freq=2000, q=1, type=2)
        noise = self.n_filter * self.n_env
        parts = [tone, noise]
        # metal (only tracks that need it)
        self.m_amp = Sig(0)
        if name in METAL_TRACKS:
            self.m_freq, self.m_hp = Sig(320), Sig(7000)
            self.m_env = TrigEnv(self.trig, exp, dur=0.1, mul=hold * self.m_amp)
            ratios = [1, 1.4471, 1.6170, 1.9265, 2.5028, 2.6637]
            sq = Mix([LFO(self.m_freq * r, type=2, sharp=1, mul=0.16) for r in ratios], voices=1)
            parts.append(ButHP(ButHP(sq, self.m_hp), self.m_hp, mul=self.m_env))
        self.out = Mix(parts, voices=1)

    def configure(self, p):
        """p: one track of a kit from kits.py."""
        amp, freq, sweep, sweep_t, decay = p.get("tone", (0, 60, 0, 0.05, 0.2))
        self.t_amp.value, self.t_freq.value, self.t_sweep.value = amp, freq, sweep
        self.t_env.dur, self.p_env.dur = decay, sweep_t
        amp, ftype, freq, q, decay, shape = p.get("noise", (0, 2, 2000, 1, 0.1, "exp"))
        self.n_amp.value = amp
        self.n_filter.type, self.n_filter.freq, self.n_filter.q = ftype, freq, q
        self.n_env.dur = decay
        self.n_env.setTable(self.tables["clap"] if shape == "clap" else self.tables["exp"])
        if self.name in METAL_TRACKS:
            amp, freq, hp, decay = p.get("metal", (0, 320, 7000, 0.1))
            self.m_amp.value, self.m_freq.value, self.m_hp.value = amp, freq, hp
            self.m_env.dur = decay

    def hit(self, vel=0.8):
        self.manual_vel.value = vel
        self.manual_trig.play()


class DrumKit:
    """8 voices -> tone colour (low-pass, bit-crush) -> fast compressor -> a little room reverb -> `out`."""

    def __init__(self, triggers, velocities):
        tables = {"exp": decay_table(6.0), "fast": decay_table(9.0), "clap": clap_table()}
        self.voices = [DrumVoice(n, triggers[i], velocities[i], tables) for i, n in enumerate(TRACKS)]
        self.level = SigTo(0.5, time=0.2)
        self.lp, self.bits, self.srscale = SigTo(16000, time=0.3), Sig(16), Sig(1)
        self.send = SigTo(0.12, time=0.3)
        bus = Mix([v.out for v in self.voices], voices=1)
        coloured = Degrade(ButLP(bus, self.lp), bitdepth=self.bits, srscale=self.srscale)
        coloured = Compress(coloured, thresh=-14, ratio=6, risetime=0.001, falltime=0.12, lookahead=5, knee=0.4)
        room = Freeverb(coloured, size=0.55, damp=0.6, bal=1.0, mul=self.send)
        self.out = Mix([coloured, room], voices=2, mul=self.level)
        self.kit = None
        self.set_kit("808")

    def set_kit(self, name):
        kit = KITS[name]
        self.kit = name
        for v in self.voices:
            v.configure(kit["tracks"].get(v.name, {}))
        bus = kit.get("bus", {})
        self.lp.value = bus.get("lp", 16000)
        self.bits.value, self.srscale.value = bus.get("bits", 16), bus.get("srscale", 1.0)
        self.send.value = bus.get("room", 0.12)

    def labels(self):
        return KITS[self.kit].get("labels", {})

    def hit(self, track, vel=0.8):
        self.voices[track].hit(vel)

    def set_level(self, v):
        self.level.value = max(0.0, min(1.2, v))
