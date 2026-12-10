# Software: what is installed, how it is launched, where settings and data live

Everything George uses is started from the menu. Graphical apps run alone, full screen, in **cage** (a kiosk
Wayland compositor): one app per cage, with no window manager, so pop-up windows and dialogs can be awkward.

## The menu (`writer-menu`)
- ~/.local/bin/writer-menu (main menu) and ~/.local/lib/wm:
  - `menu-lib.sh`: helpers `msg`, `ask`, `sub`, `pause`, `volume`, `wiki`, `backup_now`.
  - `menu-sections.sh`: the submenus `menu_tools`, `menu_read`, `menu_organise`, `menu_play`, `menu_connect`, `menu_system`.
  - `menu-extras.sh`: `status` (the header, with the ghost companion: its face and a line change with a low battery
    (15% or less, unplugged), a hot processor (80 °C or more), today's words, the streak and the time of day; the radio
    station), `celebrate` (once a day, when the goal is reached), `lock_settings`, `radio_menu`, `today_card`,
    `about_machine` (System > About this machine: `machine-info`, a read-only health report: battery health,
    temperatures, fan, memory, disks, Wi-Fi, camera, microphone, Bluetooth, GPS).
- whiptail dialogs. The colours are in NEWT_COLORS in writer-menu. The header (`status`) shows a text ghost, the date, battery,
  volume, last backup, today's words and the Mac mini's state.
- Main menu letters: f Focus writing, w Word processor, a LaTeX, n New document, g The ghost's day, t Typewriter,
  d Dictionary & tools, r Read, o Organise, p Play, c Connect, s System.

## Writing apps (all work in ~/writing; ~/Documents is a symlink to it)
| Menu | Launcher | App | Settings |
|---|---|---|---|
| Focus writing | `write` | Ghostwriter 25.04 (Markdown, live preview, autosave) | ~/.config/kde.org/ghostwriter.conf (restores the last file); spelling via KDE Sonnet: ~/.config/KDE/Sonnet.conf (en_US) |
| Word processor | `wp` | LibreOffice Writer 26.8, dark, .docx by default | ~/.config/libreoffice/4/user (defaults from ~/setup/libreoffice-defaults.xcu) |
| LaTeX editor | `tex` | TeXstudio 4.8 + TeX Live; builds with latexmk (XeLaTeX for fontspec, biber) | ~/.config/texstudio/texstudio.ini; ~/.latexmkrc |
| Typewriter | wordgrinder | WordGrinder (text-only) | ~/.wordgrinder |
| New document | `new_document` in menu-lib | copies a style from ~/writing/templates | |

- After `write`, `wp` and `tex` close, they run `writing-backup`.
- Spelling dictionaries: ~/.local/share/hunspell/en_US = US English plus medical terms (DICPATH points there),
  and the system dictionaries in /usr/share/hunspell.
- Fonts: Carlito and Caladea stand in for Calibri and Cambria, so Word documents keep their layout.

## Document tools (Dictionary & tools menu)
- `export-doc FILE.md [docx|pdf|both] [STYLE]`: pandoc export to ~/writing/exports.
- `convert-doc FILE FORMAT [STYLE]`: converts between md, docx, odt, tex, html, epub, rtf, txt and pdf (pandoc and LibreOffice).
- `make-templates`: builds the Word styles in ~/writing/templates/*.docx (list in STYLES.txt). LaTeX templates are in
  ~/writing/templates/latex.
- `scanner` (Dictionary & tools > Page scanner; ~/.local/lib/page_scanner, INTERFACE.md): hold a page up to the webcam;
  it is found, straightened, cleaned and read by tesseract (offline), then saved as ~/writing/scans/scan-DATE.md with
  the page pictures in ~/writing/scans/images (backed up). Auto takes the picture when the page is still. Small print:
  hold the page sideways (it is turned upright by trying both ways). The camera is only on while the scanner is open.
- `portraits` (Play > Funny portraits, or Portraits in the scanner): the webcam as a funhouse mirror. Styles: Scanner
  warp (the scanner's own straightening of whatever outline it finds: George's favourite accident, kept unchanged),
  Big head, Tiny head, Long face, Swirl, Wobble, Twins (these follow the face). Saved in ~/writing/portraits (backed up).
- `define WORD`: dictd (GCIDE and WordNet, local) plus the LibreOffice thesaurus.
- `wordcount update|today|report|goal N`: daily words written, kept in ~/writing/writing-log.csv. The goal is in
  ~/writing/.writing-goal.

## Reading
- **Research feeds:** newsboat. Feeds are in ~/.newsboat/urls; settings in ~/.newsboat/config (Esc = back, newest first).
  - `pubmed-feed "QUERY"` and `biorxiv-feed SUBJECT` are exec: feeds. PubMed requests must never include George's email or
    other personal details; they send `tool=writing-machine-newsreader` only.
- **Web:** `browse URL` = w3m wrapped in `esc-wrap`, so Esc goes back a page and closes on the first page.
  - The start page is ~/.local/share/start.html; settings are in ~/.w3m/config (cookies on).
  - PubMed article links open through `pubmed-page`, an abstract page built from NCBI efetch, because pubmed.ncbi.nlm.nih.gov needs JavaScript.
  - Always start w3m through `browse`.
- **Offline Wikipedia:** `wiki-reader` (~/.local/lib/wiki_reader, PyQt6 WebEngine; read its INTERFACE.md).
  - It starts `kiwix-serve` on 127.0.0.1:8090 if needed (`kiwix-start`, also used by `ghost-today` for "on this day"). kiwix's own web front page needs JavaScript, so don't send people there.
  - Saved and recent articles, theme and text size are kept in ~/.local/share/wiki_reader/state.json. Log: ~/logs/wiki-reader.log.
  - `wiki-download FILE.zim` fetches a new ZIM to the card and checks its SHA-256.
  - Two ZIMs are served. Links prefer the illustrated copy (top_maxi) when it has the article and fall back to the
    text-only copy (kiwix.py `best_url`). The reading style is set as a constructed stylesheet (`document.adoptedStyleSheets`, pages.py `EARLY_CSS_JS`) when each page is created, before it draws, so there is no white flash. A `<style>` element cannot be used then: the page has no elements yet.

## Organise
- `calcurse`: calendar and to-do. Settings and keys are in ~/.config/calcurse; Esc quits; cancel is Ctrl+Q; autosave is on.
- `calc`: calculator (~/.local/lib/calculator, pygame; INTERFACE.md). Its tape is kept in ~/.local/share/calculator/history.json.
  Its **TI-84** button sends the answer to a letter (A-Z, θ) on a plugged-in TI-84, or brings the TI-84's numbers here.
- `graph`: **Ghost Graph** (Organise > Graphs; ~/.local/lib/ghost_graph, INTERFACE.md): a graphing calculator.
  - Lines: `y = x^2 - 3`, `x = 3`, polar `r = 2sin(3θ)`, parametric `(cos t, sin t) {0, 2π}`, points `(1,2), (2,4)`,
    shading `y < x^2`. Other letters (a, b, k) get sliders (drag or ▶ to animate).
  - Touch: drag to move, pinch to zoom, tap a line to trace (x, y, slope); roots, highest/lowest points and crossings
    are marked; Area shades and measures between two taps. Table of values. Fit, Square, Home.
  - Data: CSV/TSV/TXT files anywhere in ~/writing, the TI-84's lists, or samples; fits (line, quadratic, cubic,
    exponential, power, log, logistic, Hill) with r²; Add to graph.
  - Examples gallery (16); Save graph / Save picture to ~/writing/graphs (backed up). The graph in use is kept in
    ~/.local/share/ghost_graph/last.json.
  - To TI-84: sends the y = … lines as Y1-Y9 and slider values as letters; press GRAPH on the calculator.
- `ti84`: **TI-84 Link** (Organise > TI-84 Link; ~/.local/lib/ti84link, INTERFACE.md): George's TI-84 Plus on USB.
  - Screen & keys: the calculator's screen, live and big, with a touch keypad (2nd, ALPHA) and keyboard typing; Save picture
    to ~/writing/ti84/screens.
  - Programs: what is on the TI-84 and the library; an editor for TI-BASIC as text (check, save, send, send & run).
    Ready-made programs in ~/.local/share/ti84link/programs (prime factors, quadratic solver, Collatz, pi from darts,
    birthday puzzle, loan payments, lab helper, guess my number, two dice, chaos game, spirograph, Roman numerals,
    snake); George's own in ~/writing/ti84 (backed up).
  - Numbers & lists: A-Z, θ and L1-L6 with summaries, charts and a line of best fit; tap a number to put it on the
    calculator's tape.

## Play
- `synth`: Ghost Synth (~/.local/lib/ghost_synth, pyo audio + pygame; INTERFACE.md). Modes: Play, Ambient, Drums and Mic.
  - The drum machine's grooves are saved in ~/.local/share/ghost_synth/grooves.json.
  - The "vol" button is the system volume (sysvol.py).
  - Record saves WAVs to ~/music/recordings (not in ~/writing: too big for the git backup). Loop repeats what you played.
  - **Mic** mode (mic.py, mic_ui.py): Tuner; Hum a tune (sing a phrase, the notes appear; play, snap to the scale,
    move by octaves, or loop it in Play mode); Clap tempo (sets the drums' tempo). The microphone capture is switched on
    only while Mic mode is showing and put back (off) afterwards. Nothing is recorded to disk.
- `radio list | play NAME | stop | now`: internet radio (mpg123 in the user unit "radio"). Stations: ~/.config/radio/stations
  (`Name|URL`, MP3 streams only). Log ~/.cache/radio.log; the current station is in ~/.cache/radio-station.
- `drawpad`: finger painting (~/.local/lib/drawpad; INTERFACE.md). Drawings: ~/writing/drawings (backed up).
- `world-map`: world map with your location (~/.local/lib/ghost_map; INTERFACE.md). Map data: ~/.local/share/ghost_map
  (Natural Earth: borders, states, rivers, lakes, roads, railways, built-up areas, sea depths, glaciers, shaded terrain,
  seas, mountains, peaks, airports; about 200 MB of memory while open).
  From zoom 8 on: **OpenStreetMap** from the memory card, /media/library/maps/*.pmtiles (Protomaps basemap):
  world-z10 (3.8 GB: towns and roads everywhere) and full detail for the US (every street, building, park, road name
  and point of interest): usa-lower48-z15 (19 GB), alaska-z15 (1.3 GB), hawaii-z15 (32 MB). Zooms to street level (17). Tiles load on a thread; the map draws a coarser picture first and
  sharpens. Without the card it works as before (Natural Earth only, zoom 14 at most).
  GPS on USB, otherwise an estimate from the internet address (ipapi.co, cached in ~/.cache/ghost_map).
- `sky`: Sky tonight (~/.local/lib/ghost_sky; INTERFACE.md): the sky above you as a circle (stars to magnitude 6,
  constellations, Milky Way, planets, the Moon's phase, the Sun), −1 h / Now / +1 h / Tonight, tap to name, drag to turn.
  Offline astronomy (checked against Skyfield/JPL: within a few arcminutes, rise and set within 2 min). Star data:
  ~/.local/share/ghost_sky/sky.npz (d3-celestial, BSD). Location as the map (GPS, else internet); the last one is kept
  in ~/.cache/ghost_sky/place.json for the daily card.
- `gtypist`: typing tutor.
- The games (frotz, bastet, nsnake, ninvaders, moon-buggy, bsdgames, stockfish) were removed at George's request.

## Daily card
- `ghost-today [card|word|line]`: word of the day (/usr/share/dict/words + WordNet), sky tonight (sunrise and sunset,
  the Moon, planets: ghost_sky, for the last known place), on this day (offline Wikipedia),
  a writing prompt (~/.local/share/ghost-today/prompts.txt), a quote (fortune). Cached in ~/.cache/ghost-today/DATE.json.

## Connect
- `ask-claude`: you, in tmux session "claude" inside cage + foot. Log: ~/logs/claude.log. ~/.local/bin/claude is the
  Claude Code installer's link (George installed it; leave it alone).
- `term`: foot full screen, running tmux session "main". The tmux prefix is Ctrl+a; settings are in ~/.tmux.conf.
- `jobs-monitor`: the Mac mini's jobs (read-only key).
- `robot-console`: the robot hub (robotd, ZMQ JSON) on the mini, through an ssh tunnel (id_robot).
- `remote`: a full session on the mini (mosh, with ssh as fallback) using George's passphrase key.

## Shared code
- ~/.local/lib/ghost_art: `ghost_svg(height, mood)` (SVG) and `pygame_ghost.ghost_surface()` / `draw_floating()`.
  - Moods: happy, calm, surprised, sleepy, wink, sad.
  - Apps add this folder to sys.path.
- `esc-wrap`: a pty wrapper that gives a lone Esc a "back" meaning (`--send BYTES`, `--or-quit MSG KEYS`).

## Testing tools (see changing-things.md)
- `offscreen`: run a graphical app in a hidden headless cage and type into it or screenshot it.
- `test-menu`: drive a hidden copy of the menu, or any terminal program, in tmux.
- Packages used: wtype, wlrctl, grim.

## Main packages (Debian)
ghostwriter, libreoffice-writer (+ gtk3), texstudio, texlive (latex-extra, xetex, biber), wordgrinder, pandoc,
calcurse, newsboat, w3m, foot, tmux, cage, grim, wtype, wlrctl, kiwix-tools, python3-pyo, python3-pygame,
python3-pyqt6.qtwebengine, qt6-svg-plugins, qt6-gtk-platformtheme, gtypist, python3-serial, mpg123, fortunes-min, wamerican,
python3-usb, python3-opencv, tesseract-ocr (+ -eng, -osd), v4l-utils, dict + dictd (gcide, wn), hunspell
(en-us, en-gb, en-med and others), mosh, whiptail, plymouth, python3-evdev, python3-zmq, fonts-crosextra-carlito
and fonts-crosextra-caladea.
Install with `sudo apt-get install -y PKG`. Then add it to ~/setup/setup-writing-machine and note it in CHANGES.md.

## Setup scripts (~/setup = config/ in the master copy)
- `setup-writing-machine`: packages, dictionaries, app settings, templates.
- `setup-extras`: boot screen, console font, job monitor, sound, feeds, homekey + PIN lock, radio/map/daily-card/scanner packages.

Both scripts are idempotent (safe to run again). ~/setup also holds the default settings files for LibreOffice, Ghostwriter and TeXstudio, the LaTeX
templates and the Plymouth theme.

## Logs
~/logs: one log per app (ghostwriter, libreoffice, texstudio, synth, calc, wiki-reader, term, claude,
writing-backup, wiki-download, drawpad, world-map, sky, scanner, ti84, graph). Many warnings in them are harmless (xkbcomp keysyms, "jack server is not
running", AT-SPI, xdg_surface configure).
