"""Audio engine for Ghost Synth (pyo).

- 4 finger voices (`touch_on` -> Voice.move/off): pitch glides, brightness follows the finger.
- 8 bell voices used round-robin for short notes (`bell`): taps in ambient mode and the scenes.
- ambient beds (`beds`): a slow drone, ocean waves, rain.
Everything goes through chorus, a large reverb and a limiter; the drum machine (`engine.drums`, a
sequencer.Sequencer) joins at the limiter. `Engine(offline="x.wav", seconds=10)`
renders to a file instead of the sound card (to test without speakers).
"""
from pyo import (Adsr, ButHP, ButLP, Chorus, Compress, Fader, FM, Freeverb, Mix, MoogLP, Noise,
                 Randi, Selector, Server, Sine, SigTo, SuperSaw, midiToHz)

SCALES = {
    "Pentatonic": [0, 2, 4, 7, 9],
    "Minor pentatonic": [0, 3, 5, 7, 10],
    "Major": [0, 2, 4, 5, 7, 9, 11],
    "Minor": [0, 2, 3, 5, 7, 8, 10],
    "Dorian": [0, 2, 3, 5, 7, 9, 10],
    "Japanese (In)": [0, 1, 5, 7, 8],
    "Whole tone": [0, 2, 4, 6, 8, 10],
}
SOUNDS = ["Pad", "Glass", "Bell", "Organ"]
MAX_VOICES, BELLS = 6, 8          # 4 fingers + 2 for the looper


def output_device():
    """The ALSA "default" device (dmix on the speakers, /etc/asound.conf). pyo's own choice is the first
    device it can open, often an HDMI port: the C720's card numbers swap between boots."""
    from pyo import pa_get_output_devices
    names, idx = pa_get_output_devices()
    for want in ("default", "PCH"):
        for n, i in zip(names, idx):
            if n == want or (want == "PCH" and "PCH" in n):
                return i
    return idx[0] if idx else 0


def note_in_scale(pos, root=48, scale="Pentatonic", octaves=3):
    """pos 0..1 across the screen -> a MIDI note locked to the scale."""
    steps = SCALES[scale]
    n = len(steps) * octaves
    i = min(n, max(0, int(pos * (n + 1))))
    return root + 12 * (i // len(steps)) + steps[i % len(steps)]


def hz(note):
    return midiToHz(note)


class Voice:
    """One finger. All four timbres exist; a Selector picks one (switching is click-free)."""

    def __init__(self):
        self.freq = SigTo(220, time=0.06)
        self.bright = SigTo(0.5, time=0.08)
        self.which = SigTo(0, time=0.05)
        self.env = Adsr(attack=0.04, decay=0.3, sustain=0.75, release=1.4, dur=0, mul=0.2)
        pad = MoogLP(SuperSaw(self.freq, detune=0.45, bal=0.7), freq=self.bright * 4500 + 250, res=0.25)
        glass = FM(self.freq, ratio=1.4142, index=self.bright * 3 + 0.5, mul=0.8)
        bell = FM(self.freq, ratio=3.5, index=self.bright * 5 + 1, mul=0.7)
        organ = Mix([Sine(self.freq, mul=0.5), Sine(self.freq * 2, mul=self.bright * 0.25),
                     Sine(self.freq * 3, mul=self.bright * 0.12)], voices=1)
        self.out = Selector([pad, glass, bell, organ], voice=self.which, mul=self.env)
        self.busy = False

    def set_sound(self, sound):
        self.which.value = SOUNDS.index(sound)

    def on(self, f, bright):
        self.freq.value, self.bright.value = f, bright
        self.env.play()
        self.busy = True

    def move(self, f, bright):
        self.freq.value, self.bright.value = f, bright

    def off(self):
        self.env.stop()
        self.busy = False


class Bell:
    def __init__(self):
        self.freq = SigTo(440, time=0.001)
        self.env = Adsr(attack=0.005, decay=4.0, sustain=0, release=0.1, dur=4.2, mul=0.12)
        self.index = Adsr(attack=0.005, decay=2.0, sustain=0.1, release=0.1, dur=4.2, mul=4)
        self.out = FM(self.freq, ratio=3.5, index=self.index, mul=self.env)

    def ring(self, f, amp, ratio, decay):
        self.freq.value = f
        self.out.ratio = ratio
        self.env.decay, self.env.dur, self.env.mul = decay, decay + 0.2, amp
        self.index.decay, self.index.dur = decay * 0.5, decay + 0.2
        self.env.play()
        self.index.play()


class Engine:
    def __init__(self, offline=None, seconds=10):
        if offline:
            self.server = Server(audio="offline", nchnls=2).boot()
            self.server.recordOptions(dur=seconds, filename=offline, fileformat=0, sampletype=1)
        else:
            self.server = Server(sr=44100, nchnls=2, buffersize=1024, duplex=0, audio="portaudio")
            self.server.setOutputDevice(output_device())
            self.server.boot()
        self.voices = [Voice() for _ in range(MAX_VOICES)]
        self.bells = [Bell() for _ in range(BELLS)]
        self.next_bell = 0
        self.drone_freq = SigTo(55, time=4)
        self.drone_amp = SigTo(0, time=6)
        drone = MoogLP(SuperSaw([self.drone_freq, self.drone_freq * 1.5, self.drone_freq * 2.0],
                                detune=0.3, bal=0.8, mul=[0.5, 0.25, 0.2]),
                       freq=Randi(300, 1200, freq=0.05), res=0.2, mul=self.drone_amp)
        self.ocean_amp = SigTo(0, time=6)
        swell = Sine(0.07, mul=0.5, add=0.5)
        ocean = ButLP(Noise(), freq=Randi(300, 900, freq=0.08), mul=swell * swell * self.ocean_amp)
        self.rain_amp = SigTo(0, time=6)
        rain = ButHP(Noise(), freq=3500, mul=Randi(0.2, 1, freq=30) * self.rain_amp * 0.5)
        dry = Mix([v.out for v in self.voices] + [b.out for b in self.bells] + [drone, ocean, rain], voices=2)
        wet = Freeverb(Chorus(dry, depth=0.6, feedback=0.1, bal=0.3), size=0.92, damp=0.45, bal=0.45)
        self.master_vol = SigTo(0.8, time=0.5)
        self.fade = Fader(fadein=0.5, fadeout=20, dur=0).play()
        from sequencer import Sequencer           # drum machine (its own bus: a little room, not the big reverb)
        self.drums = Sequencer()
        self.final = Compress(Mix([wet, self.drums.kit.out], voices=2), thresh=-14, ratio=4, risetime=0.01, falltime=0.2) * self.master_vol * self.fade * 2.2
        self.final.out()
        self.sound = "Pad"
        self.server.start()

    def set_sound(self, sound):
        self.sound = sound
        for v in self.voices:
            v.set_sound(sound)

    def touch_on(self, f, bright):
        free = next((v for v in self.voices if not v.busy), None)
        if free is not None:
            free.on(f, bright)
        return free

    def bell(self, f, amp=0.12, ratio=3.5, decay=4.0):
        b = self.bells[self.next_bell]
        self.next_bell = (self.next_bell + 1) % BELLS
        b.ring(f, amp, ratio, decay)

    def beds(self, drone=0.0, ocean=0.0, rain=0.0, drone_hz=None):
        self.drone_amp.value, self.ocean_amp.value, self.rain_amp.value = drone, ocean, rain
        if drone_hz:
            self.drone_freq.value = drone_hz

    def volume(self, v):
        self.master_vol.value = max(0.0, min(1.0, v))

    def fade_out(self, seconds=20):
        self.fade.fadeout = seconds
        self.fade.stop()

    def fade_in(self):
        self.fade.play()

    def stop(self):
        self.server.stop()
        self.server.shutdown()
