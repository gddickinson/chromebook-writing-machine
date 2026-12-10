# Ghost Synth: navigation map

Touch instrument + ambient soundscapes + drum machine + Mic mode (tuner, hum a tune, clap tempo). Run: `synth` (cage, full screen).
`python3 main.py --test-audio out.wav` renders offline (24-bit WAV); `--screenshot x.png` draws every screen (Mic mode with a fake microphone). `python3 test_mic.py` tests pitch, hum and clap detection with made-up sounds.

| File | Contents |
|------|----------|
| main.py | Entry point. SDL set-up (libdecor off: cage would hang), Engine + App, test/screenshot modes |
| engine.py | `Engine`: pyo server, 6 `Voice`s (4 fingers + 2 for the looper) (Pad/Glass/Bell/Organ), 8 `Bell`s, beds (drone/ocean/rain), reverb, limiter; owns `engine.drums` |
| scenes.py | `SCENES`, `Scene`: generative ambient scenes (bells, drone moves, density) |
| sysvol.py | System volume (amixer Master on PCH): get, change, toggle_mute; shared with the keyboard keys |
| (../ghost_art) | Shared ghost drawings: a corner ghost in Play, a drifting ghost in Ambient, a hopping ghost on the drum strip |
| ui.py | `App`: top bar (volume button = system volume, polled every 0.5 s), Play/Ambient/Drums modes, touch handling, drawing, Esc/Space keys; feeds notes to the drums |
| widgets.py | Colours, `Button`, `Fonts`, `text()`, `button()`, `Picker` (pop-up chooser) |
| drum_ui.py | `DrumScreen`: step grid + controls (Drums mode) and the drum strip under Play/Ambient |
| sequencer.py | `Sequencer`: sample-accurate clock (Seq/Counter/DataTable), bar-by-bar arrangement, Auto follow, fills, song mode, tap tempo |
| drumkit.py | `DrumVoice` (tone + noise + metal parts), `DrumKit` (8 voices, colour, compressor, room) |
| kits.py | `TRACKS`, `KITS` (808, 909, Acoustic, Electro, Lo-fi, Soft, Hand drums), `label()` |
| presets.py | `PATTERNS` (20 styles), `ARRANGEMENTS` (7), `LEVEL_NAMES` |
| mic.py | `Mic` (arecord from plughw:CARD=PCH at 22 050 Hz in a thread; switches the capture on while open and back as it was on stop), `yin()` pitch, `midi_of`, `note_name`, `snap()` to a scale, `segment_notes()` (humming -> notes), `ClapCounter` (claps -> BPM) |
| mic_ui.py | `MicScreen` (Mic mode): Tuner (note, cents needle), Hum a tune (Listen / Stop, piano roll, Play, Snap, Octave, Loop it -> `Looper.load` and Play mode), Clap tempo (sets the drums' tempo; ignored while the drums play) |
| test_mic.py | Tests for mic.py with synthetic hums and claps |
| recorder.py | `Recorder` (● Record: master output to ~/music/recordings/synth-DATE.wav, 16-bit, 30 min cap), `Looper` (↻ Loop: records finger notes, replays them round and round; snapped to whole drum bars when the drums play; uses the 2 spare voices; `load()` takes a ready-made loop from Mic mode) |
| grooves.py | Groove dicts: `from_preset`, `variant` (levels 0-3), `with_fill`, `crash`, `surprise` (Euclidean), save/load "My grooves" (~/.local/share/ghost_synth/grooves.json) |

Flow: ui.App → engine.Engine → sequencer.Sequencer → drumkit.DrumKit (uses kits); Sequencer uses grooves/presets;
drum_ui.DrumScreen drives Sequencer and uses widgets. The sequencer's `_bar_end` runs in pyo's audio thread.
