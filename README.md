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
- **Ghost Graph**, a touch graphing calculator: functions, polar and parametric curves, inequalities, sliders,
  tracing, roots and turning points, areas, tables, data with curve fits, and sending formulas to a TI-84.
- **Small extras:** a touch calculator, a TI-84 Plus link, a star chart, an offline world map (street level, from OpenStreetMap), a drawing pad, internet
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

Zoomed in past the country scale, the map switches to **OpenStreetMap** vector tiles stored on the memory card: the
whole world down to towns and roads, and every street, building, park and named place in the US. Street names run
along the roads. It stays offline, and the Celeron draws a new place in about a second.

![Region view around Kansas City](docs/figures/map-region.png)
![Chicago at city scale](docs/figures/map-city.png)
![Midtown Manhattan at street level](docs/figures/map-streets.png)
![Downtown Honolulu](docs/figures/map-honolulu.png)

**TI-84 Link**: talks to a TI-84 Plus graphing calculator over USB. It mirrors the calculator's screen, has a
TI-BASIC editor and a library of ready-made programs, and charts the calculator's lists.

![TI-84 Link program library](docs/figures/ti84-programs.png)
![TI-84 Link lists with a line of best fit](docs/figures/ti84-lists.png)

**Ghost Graph**: type formulas the way you would write them (`y = a(x − h)^2 + k`, `r = 4cos(kθ)`,
`(cos 3t, sin 2t) {0, 2π}`, `y < 4 − x^2`). Any other letter gets a slider that can animate. Drag to move, pinch
to zoom, and tap a curve to trace it; roots, highest and lowest points and crossings are found and marked, and
Area measures between two taps. A gallery has 16 ready-made graphs (roses, spirographs, Lissajous figures, a
butterfly, Fourier series…), and graphs and pictures save into the backed-up writing folder.

![Ghost Graph examples gallery](docs/figures/graph-examples.png)
![A spirograph with sliders](docs/figures/graph-sliders.png)
![Tracing a cubic and measuring the area under it](docs/figures/graph-trace-area.png)

Its **Data** screen plots tables from CSV files, the TI-84's lists or sample data, and fits a straight line,
polynomial, exponential, power, log, logistic or Hill (dose-response) curve, with r² and the EC50 or doubling
time where it applies. **To TI-84** sends the `y = …` lines to the calculator's Y= screen, and slider values to
its letter variables.

![Fitting a dose-response curve to enzyme data](docs/figures/graph-data-fit.png)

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
| `ghost_graph` | Graphing calculator: formulas, sliders, tracing, tables, data fits, TI-84 Y= transfer |
| `ghost_sky` | Offline planetarium |
| `ghost_map` | Offline world map with GPS: Natural Earth, plus OpenStreetMap vector tiles (PMTiles) from the memory card down to street level |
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
