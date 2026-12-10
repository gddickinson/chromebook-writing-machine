"""Drum kits: settings for drumkit.DrumVoice (all sounds are synthesised, no samples).

Per track:
  tone  = (amp, freq Hz, pitch sweep (x freq at the start), sweep time s, decay s)
  noise = (amp, filter type 0 low-pass / 1 high-pass / 2 band-pass, freq Hz, Q, decay s, "exp"|"clap")
  metal = (amp, base freq Hz, high-pass Hz, decay s)       hats, cowbell, tambourine only
bus: lp (Hz), bits / srscale (lo-fi crush), room (reverb send). labels: names shown for this kit.
"""

TRACKS = ["kick", "snare", "clap", "hat", "open", "tom_lo", "tom_hi", "perc"]
NAMES = {"kick": "Kick", "snare": "Snare", "clap": "Clap", "hat": "Hi-hat", "open": "Open hat",
         "tom_lo": "Low tom", "tom_hi": "High tom", "perc": "Cowbell"}
METAL_TRACKS = {"hat", "open", "perc"}

KITS = {
    "808": {"tracks": {
        "kick": {"tone": (1.0, 48, 2.5, 0.03, 0.65)},
        "snare": {"tone": (0.35, 185, 0.5, 0.02, 0.12), "noise": (0.55, 1, 1500, 0.7, 0.18, "exp")},
        "clap": {"noise": (0.9, 2, 1100, 1.2, 0.30, "clap")},
        "hat": {"metal": (0.55, 320, 7500, 0.05), "noise": (0.08, 1, 9000, 0.7, 0.03, "exp")},
        "open": {"metal": (0.5, 320, 7000, 0.42)},
        "tom_lo": {"tone": (0.8, 92, 0.6, 0.04, 0.42)},
        "tom_hi": {"tone": (0.7, 145, 0.6, 0.04, 0.32)},
        "perc": {"metal": (0.4, 540, 700, 0.28)},
    }, "bus": {"room": 0.10}},
    "909": {"tracks": {
        "kick": {"tone": (1.0, 54, 3.0, 0.02, 0.38), "noise": (0.15, 1, 3000, 0.7, 0.012, "exp")},
        "snare": {"tone": (0.4, 200, 0.4, 0.02, 0.10), "noise": (0.75, 1, 2200, 0.7, 0.22, "exp")},
        "clap": {"noise": (0.95, 2, 1300, 1.0, 0.28, "clap")},
        "hat": {"metal": (0.5, 380, 8500, 0.045), "noise": (0.12, 1, 10000, 0.7, 0.035, "exp")},
        "open": {"metal": (0.45, 380, 7500, 0.32), "noise": (0.1, 1, 9000, 0.7, 0.3, "exp")},
        "tom_lo": {"tone": (0.8, 110, 0.8, 0.03, 0.35)},
        "tom_hi": {"tone": (0.7, 165, 0.8, 0.03, 0.28)},
        "perc": {"tone": (0.5, 480, 0.0, 0.01, 0.03), "noise": (0.4, 2, 2500, 3, 0.02, "exp")},
    }, "labels": {"perc": "Rimshot"}, "bus": {"room": 0.12}},
    "Acoustic": {"tracks": {
        "kick": {"tone": (0.95, 62, 1.5, 0.015, 0.26), "noise": (0.25, 0, 1200, 0.7, 0.05, "exp")},
        "snare": {"tone": (0.3, 215, 0.3, 0.01, 0.08), "noise": (0.75, 2, 3200, 0.6, 0.24, "exp")},
        "clap": {"tone": (0.4, 520, 0.0, 0.01, 0.025), "noise": (0.35, 2, 1800, 2, 0.03, "exp")},
        "hat": {"noise": (0.45, 1, 7500, 0.7, 0.05, "exp"), "metal": (0.15, 420, 8000, 0.05)},
        "open": {"noise": (0.4, 1, 6000, 0.7, 0.45, "exp"), "metal": (0.15, 420, 7000, 0.45)},
        "tom_lo": {"tone": (0.8, 98, 0.3, 0.02, 0.45), "noise": (0.1, 0, 800, 0.7, 0.05, "exp")},
        "tom_hi": {"tone": (0.7, 158, 0.3, 0.02, 0.35), "noise": (0.1, 0, 1200, 0.7, 0.05, "exp")},
        "perc": {"metal": (0.3, 700, 5000, 0.16), "noise": (0.2, 1, 7000, 0.7, 0.15, "exp")},
    }, "labels": {"clap": "Cross-stick", "perc": "Tambourine"}, "bus": {"room": 0.22}},
    "Electro": {"tracks": {
        "kick": {"tone": (1.0, 44, 4.0, 0.05, 0.5)},
        "snare": {"tone": (0.4, 240, 1.0, 0.03, 0.1), "noise": (0.8, 1, 1200, 0.7, 0.15, "exp")},
        "clap": {"noise": (1.0, 2, 1500, 1.5, 0.22, "clap")},
        "hat": {"metal": (0.45, 420, 9000, 0.03)},
        "open": {"metal": (0.45, 420, 8000, 0.25)},
        "tom_lo": {"tone": (0.8, 120, 1.5, 0.06, 0.3)},
        "tom_hi": {"tone": (0.7, 180, 1.5, 0.06, 0.25)},
        "perc": {"tone": (0.6, 900, 4.0, 0.08, 0.12)},
    }, "labels": {"tom_lo": "Synth tom", "tom_hi": "Synth tom 2", "perc": "Zap"}, "bus": {"room": 0.08}},
    "Lo-fi": {"tracks": {
        "kick": {"tone": (0.95, 58, 1.8, 0.02, 0.3), "noise": (0.2, 0, 900, 0.7, 0.04, "exp")},
        "snare": {"tone": (0.3, 200, 0.3, 0.01, 0.1), "noise": (0.6, 2, 2200, 0.5, 0.2, "exp")},
        "clap": {"noise": (0.7, 2, 1000, 1.0, 0.25, "clap")},
        "hat": {"noise": (0.4, 1, 6000, 0.7, 0.04, "exp"), "metal": (0.12, 380, 7000, 0.04)},
        "open": {"noise": (0.35, 1, 5000, 0.7, 0.3, "exp")},
        "tom_lo": {"tone": (0.75, 95, 0.3, 0.02, 0.35)},
        "tom_hi": {"tone": (0.65, 150, 0.3, 0.02, 0.28)},
        "perc": {"tone": (0.5, 820, 0.1, 0.005, 0.07)},
    }, "labels": {"perc": "Woodblock"}, "bus": {"lp": 4200, "bits": 8, "srscale": 0.5, "room": 0.15}},
    "Soft": {"tracks": {
        "kick": {"tone": (0.6, 55, 0.8, 0.03, 0.4)},
        "snare": {"noise": (0.35, 2, 2600, 0.5, 0.32, "exp")},
        "clap": {"noise": (0.45, 2, 2200, 4, 0.06, "exp")},
        "hat": {"noise": (0.25, 1, 6000, 0.7, 0.09, "exp")},
        "open": {"noise": (0.2, 1, 5000, 0.7, 0.6, "exp")},
        "tom_lo": {"tone": (0.55, 88, 0.2, 0.03, 0.5)},
        "tom_hi": {"tone": (0.5, 132, 0.2, 0.03, 0.4)},
        "perc": {"tone": (0.45, 780, 0.1, 0.005, 0.06)},
    }, "labels": {"snare": "Brush", "clap": "Snap", "hat": "Shaker", "open": "Long shaker", "perc": "Woodblock"},
        "bus": {"lp": 7000, "room": 0.35}},
    "Hand drums": {"tracks": {
        "kick": {"tone": (0.8, 175, 0.3, 0.01, 0.32)},
        "snare": {"tone": (0.4, 330, 0.2, 0.005, 0.06), "noise": (0.5, 2, 2000, 1, 0.05, "exp")},
        "clap": {"noise": (0.8, 2, 1200, 1.2, 0.25, "clap")},
        "hat": {"noise": (0.35, 1, 5000, 0.7, 0.07, "exp")},
        "open": {"metal": (0.35, 900, 6000, 0.22), "noise": (0.25, 1, 7000, 0.7, 0.2, "exp")},
        "tom_lo": {"tone": (0.75, 280, 0.25, 0.008, 0.2)},
        "tom_hi": {"tone": (0.7, 410, 0.25, 0.008, 0.15)},
        "perc": {"metal": (0.38, 400, 700, 0.3)},
    }, "labels": {"kick": "Low conga", "snare": "Slap", "hat": "Shaker", "open": "Tambourine",
                  "tom_lo": "Low bongo", "tom_hi": "High bongo"}, "bus": {"room": 0.2}},
}


def label(kit, track):
    return KITS[kit].get("labels", {}).get(track, NAMES[track])
