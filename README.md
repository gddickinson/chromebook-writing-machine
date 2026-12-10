# Ghost Writing Machine

<img src="docs/figures/ghost.png" alt="The ghost mascot holding a pencil" width="220" align="right">

An old **Acer C720P Chromebook** (2013, Celeron 2955U, 2 GB RAM, 1366×768 touchscreen) turned into a quiet,
distraction-free **writing computer**. It runs Debian 13 with no desktop. It boots straight into a text menu,
and each app opens alone and full screen. A small ghost is the theme throughout, from the boot screen to the
apps.

Everything here is the master copy of what is installed on the machine: launchers, apps, settings and setup
scripts.

## What it does

- **Writing first.** Ghostwriter (Markdown) is one key away, alongside LibreOffice Writer (Word `.docx` by
  default), TeXstudio with TeX Live, and WordGrinder as a typewriter. Documents are committed to git and pushed
  to a backup machine on the local network every 2 minutes.
- **Writing tools:** word counts with a daily goal and streak, offline dictionary and thesaurus, Word styles,
  pandoc export and conversion (Markdown, docx, odt, LaTeX, PDF, EPUB), and a webcam **page scanner** with
  offline OCR.
- **Reading:** research feeds (PubMed and bioRxiv searches, journal RSS) in newsboat, a text web browser, and
  **offline Wikipedia** (kiwix) in a custom touch-friendly reader.
- **Small extras:** a touch calculator, a TI-84 Plus link, a star chart, a world map, a drawing pad, internet
  radio, and **Ghost Synth** (ambient generator, drum machine and microphone modes).
- **Built for the hardware:** the Chromebook top-row keys are remapped (the Search key always goes back to the
  menu), a long press of the power key backs up and shuts down, closing the lid turns the screen off and can
  lock it with a PIN, and every app works by touch or keyboard.

## Screenshots

All screenshots come from the apps' own `--screenshot` modes, which use sample places, pretend devices and temporary data.

**Sky tonight**: an offline star chart for any place and time (stars, constellations, Milky Way, planets,
Moon phase, rise and set times), checked against JPL ephemerides to within a few arcminutes.

![Sky tonight star chart](docs/figures/sky-tonight.png)

**World map**: Natural Earth data drawn with shaded relief, roads, rivers, peaks and place names. Zoom and pan
by touch. Location comes from a USB GPS when one is plugged in.

![World map of the Alps](docs/figures/world-map.png)

**TI-84 Link**: talks to a TI-84 Plus graphing calculator over USB. It mirrors the calculator's screen, has a
TI-BASIC editor and a library of ready-made programs, and charts the calculator's lists.

![TI-84 Link program library](docs/figures/ti84-programs.png)
![TI-84 Link lists with a line of best fit](docs/figures/ti84-lists.png)

**Calculator**: a big touch keypad with scientific functions, a live answer as you type, and a tape of past
answers. It uses its own safe parser (no `eval`), and a TI-84 button swaps numbers with the graphing calculator.

![Calculator](docs/figures/calculator.png)

**Ghost Synth**: touch to play notes in a chosen scale and sound (pad, glass, bell, organ), over ambient scenes
or a drum machine. The drum machine has 7 synthesised kits, 20 patterns, fills, swing and song arrangements.

![Ghost Synth play mode](docs/figures/synth-play.png)
![Ghost Synth drum machine](docs/figures/synth-drums.png)

## Repository layout

| Path | Contents |
|---|---|
| `usb_installer/` | Debian preseed and late-command script for the unattended install, and a script that writes and verifies the USB stick |
| `writing_machine/home/` | The user's home folder: launchers in `.local/bin`, Python apps in `.local/lib` (each with an `INTERFACE.md`), dotfiles, and docs |
| `writing_machine/config/` | Setup scripts (`setup-writing-machine`, `setup-extras`) and the default settings they apply: LibreOffice, Ghostwriter, TeXstudio, LaTeX templates, the Plymouth boot theme, key handling (`homekey`), the PIN lock |
| `writing_machine/system/` | systemd drop-ins (autologin on tty1) |
| `writing_machine/README.md` | The full build log: every package, setting, fix and lesson learned |
| `writing_machine/home/docs/` | Reference for maintaining the machine: hardware and system, software, and how to change and test things safely |

### Apps (`writing_machine/home/.local/lib`)

| Package | What it is |
|---|---|
| `ghost_art` | The shared ghost drawing (SVG and pygame), in six moods |
| `calculator` | Touch scientific calculator with a safe expression parser and a tape |
| `ghost_synth` | pyo + pygame synthesiser: ambient scenes, drum machine, recorder, tuner and hum-to-notes |
| `ghost_sky` | Offline planetarium |
| `ghost_map` | Offline world map with GPS |
| `page_scanner` | Webcam page finder, straightener and OCR (OpenCV + tesseract) |
| `ti84link` | USB driver and app for the TI-84 Plus |
| `wiki_reader` | PyQt6 WebEngine reader for offline Wikipedia |
| `drawpad` | Finger painting |
| `wm` | The whiptail menu's sections and helpers |

## Installing

1. Replace the Chromebook firmware with [MrChromebox](https://mrchromebox.tech/)'s UEFI Full ROM (this needs the
   write-protect screw removed, and it is not easily undone).
2. Install Debian 13 with `usb_installer/preseed.cfg`. Put your own SSH public key in
   `chromebook/authorized_keys` on the stick, and change the user name in the preseed and scripts if you want a
   different one.
3. Copy the files over and run the setup scripts on the machine:
   ```
   rsync -a writing_machine/home/ chromebook.local:
   rsync -a writing_machine/config/ chromebook.local:setup/
   ssh chromebook.local '~/setup/setup-writing-machine && ~/setup/setup-extras'
   ```
   Both scripts are idempotent. The backup target, the job monitor and the robot console expect a second machine
   on the local network: edit `writing-backup`, `jobs-monitor`, `robot-console` and `remote` in
   `home/.local/bin` for your own setup, or leave them out.

## Credits

Map data: [Natural Earth](https://www.naturalearthdata.com/) (public domain). Star data:
[d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD; licence in `home/.local/share/ghost_sky`). Built
with the help of Claude Code.
