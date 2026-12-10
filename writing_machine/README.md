# Writing machine (Acer C720P, Debian 13, host chromebook.local)

Copies of everything installed on the Chromebook for the writing setup (first set up 2026-12-08).
Deploy: `rsync -a home/ chromebook.local:` and `rsync -a config/ chromebook.local:setup/`, then (with no
writing app open) run `~/setup/setup-writing-machine` there. It is idempotent.

## What runs
- tty1 autologin (`system/getty-tty1-autologin.conf`) -> `~/.bash_profile` block (`home/.bash_profile_writing`)
  -> `writer-menu` (whiptail). Touch `~/.no-autowrite` to boot to a plain prompt instead; `menu` reopens it.
- Menu: Focus = `write` (cage + Ghostwriter, Markdown) · Word processor = `wp` (cage + LibreOffice Writer,
  .docx default) · New document from a style · Typewriter (WordGrinder) · Export Markdown · Dictionary
  (`define`) · Stats/goal (`wordcount`) · Back up now · Brightness · Command prompt · Power off.

## Pieces (home/.local/bin)
| file | does |
|---|---|
| writer-menu | the start-up menu |
| write / wp | full-screen Ghostwriter / LibreOffice Writer in cage; backup on exit |
| writing-backup | `wordcount update`, git commit, push to mini (systemd user timer, every 2 min) |
| wordcount | daily words written (per-file gains since end of yesterday), goal, streak; log in ~/writing/writing-log.csv |
| make-templates | builds ~/writing/templates/<style>.docx from pandoc's reference.docx (9 styles, STYLES.txt) |
| export-doc | Markdown -> docx/pdf, optional style (PDF via LibreOffice from the styled docx) and citations |
| define | GCIDE + WordNet definitions, mythes synonyms (dictd local server) |

## Config (config/, applied by setup-writing-machine)
- `libreoffice-defaults.xcu` merged into ~/.config/libreoffice/4/user/registrymodifications.xcu: dark UI +
  colibre_dark icons, Tabbed (ribbon) toolbar, save as Word 2007-365 .docx with no format warning, autosave
  to the document every minute + backup copy, new documents from word-default.ott, work folder ~/writing.
- `ghostwriter.conf` merged into ~/.config/kde.org/ghostwriter.conf: dark, autosave, spell-check, restore session.
- GTK dark (~/.config/gtk-3.0/settings.ini; wp also sets GTK_THEME=Adwaita:dark).
- Spelling: ~/.local/share/hunspell/en_US = Debian en_US + hunspell-en-med (medical/science), found via DICPATH
  (set by write/wp). Also en_GB/AU/CA, fr, de, es (+ hyphenation, thesaurus). Grammar: LibreOffice Lightproof (English).
- Fonts: Liberation (= Times New Roman/Arial/Courier New metrics), Carlito (= Calibri), Caladea (= Cambria),
  EB Garamond, Inter, JetBrains Mono, DejaVu. Microsoft core fonts NOT installed (needs George to accept the EULA).

## Backup
`~/writing` (git) -> `george@macmini.lan:writing-backup` (non-bare, updateInstead, no deletes/force; key limited
to git-shell). `~/Documents` -> `~/writing` symlink. exports/ is not backed up (regenerate).

## Packages
First round: git cage ghostwriter qt6-wayland xwayland libgl1-mesa-dri hunspell-en-us pandoc texlive-latex-recommended
texlive-fonts-recommended texlive-xetex texlive-latex-extra lmodern fonts-ebgaramond fonts-inter fonts-jetbrains-mono
fonts-noto-color-emoji rsync unattended-upgrades. Second: libreoffice-writer libreoffice-gtk3 libreoffice-lightproof-en
libreoffice-math libreoffice-style-colibre libreoffice-help-en-us python3-docx whiptail dict dictd dict-gcide dict-wn
brightnessctl upower acpi wordgrinder fonts-crosextra-carlito fonts-crosextra-caladea fonts-liberation fonts-dejavu
hunspell-{en-gb,en-au,en-ca,en-med,fr,de-de,es} hyphen-{en-us,en-gb,fr,de,es} mythes-{en-us,en-au,fr,de,es}
(all --no-install-recommends). Admin: passwordless sudo; SSH keys only; george in group video (brightness).

## LaTeX (added 2026-12-09)
- Menu `a` = `tex` (cage + TeXstudio, Qt dark via QT_QPA_PLATFORMTHEME=gtk3 + qt6-gtk-platformtheme). Build = latexmk;
  `~/.latexmkrc` switches to XeLaTeX when the file loads fontspec/unicode-math, runs biber when needed.
  TeXstudio settings: `config/texstudio.ini` (autosave 1 min, spell+grammar+citation/ref checks, merged dictionary).
- Menu `n` -> `latex-article` copies `config/latex/article.tex` (EB Garamond, amsmath, siunitx, booktabs, BibLaTeX
  authoryear); `~/writing/references.bib` seeded with one example (Coste et al. 2010).
- Menu `c` = `convert-doc FILE FORMAT [STYLE]`: md/docx/odt/tex/html/epub/rtf -> docx/odt/pdf/tex/md/html/epub/txt
  (pandoc; equations convert both ways as native Word equations; .tex -> pdf via latexmk).
- Packages: texstudio latexmk biber texlive-science texlive-bibtex-extra texlive-publishers texlive-pictures
  texlive-plain-generic texlive-luatex chktex qt6-gtk-platformtheme. Not installable: libreoffice-texmaths (too old
  for LibreOffice 26.8). Not installed: texlive-fonts-extra (1.7 GB).

## Round 3 (2026-12-09): menu sections, Unix tools, research feeds, synth, boot screen, Mac mini, robot, Wikipedia
- Menu: `writer-menu` (main) + `~/.local/lib/wm/menu-lib.sh` (helpers) + `menu-sections.sh` (Writing tools, Read,
  Organise, Play, Connect, System). The status line adds the Mac mini line from the job monitor.
- Terminal: `term` = cage + foot (`.config/foot/foot.ini`) + tmux session "main" (`.tmux.conf`, prefix Ctrl+a).
  Tools: btop ranger ncdu bat fzf neovim emacs-nox w3m mosh (client only; no mosh-server on the mini yet).
- Feeds: newsboat (`.newsboat/urls`, `config`): `pubmed-feed "QUERY"` (NCBI E-utilities, no key; only search
  words sent), `biorxiv-feed CATEGORY` (api.biorxiv.org; the old connect.biorxiv.org RSS is gone), journal RSS,
  one keyword query feed. Web: w3m with `~/.local/share/start.html`. Calendar: calcurse. Typing: gtypist.
- Ghost Synth (`synth`; `~/.local/lib/ghost_synth/`: engine.py pyo audio, scenes.py ambient generators, ui.py
  pygame touch UI, main.py; `--test-audio x.wav` renders offline, `--screenshot x.png` draws without a display).
  12 s renders in 2.5 s on the Celeron. Audio: ALSA via portaudio; volume in the menu (amixer).
- Boot screen: Plymouth theme `config/plymouth-ghost/` (floating ghost + "writing machine"); grub quiet splash,
  hidden menu (hold Esc/Shift), i915 in initramfs. Console font TerminusBold 12x24. Applied by `config/setup-extras`.
- Mac mini: `jobs-monitor` (systemd user timer, 5 min; key id_monitor may only run ~/chromebook-access/status.sh
  there; `config/mini/status.sh`); notes when a job disappears. `remote` = full SSH with ~/.ssh/id_remote, a key
  George creates with a passphrase (not on the mini yet). The laptop's Remote Login is off.
- Robot: `robot-console` (tunnel with id_robot, which may only forward the mini's 127.0.0.1:5555; robotd JSON over
  ZeroMQ, source "chromebook": type/recent/catch_up/health/recall/remember/say). Tested against a stand-in
  robotd; the real hub was off.
- Offline Wikipedia: card (128 GB; was an NVIDIA Jetson Nano course image from 2020, user dlinano, NOT the JetBot's
  card (user jetbot); its old files deleted at George's request 2026-12-09) reformatted ext4 "library", fstab nofail at
  /media/library. `wiki-download` (resumes; SHA-256 checked) fetching wikipedia_en_all_nopic_2026-06.zim (49 GB);
  read with kiwix-serve 127.0.0.1:8090 + w3m (Read > Offline Wikipedia, which also resumes an interrupted download).

### Claude on the Chromebook (2026-12-09)
- Connect > Claude runs `ask-claude`: Claude Code in cage/foot, tmux session "claude". George installs it himself (official installer); sign-in via link on another device.
- mosh on the mini (Homebrew, firewall allowed); `remote` uses mosh for the mini, ssh fallback. id_remote (passphrase) added to the mini.

### Keys and fixes (2026-12-09)
- **Esc = back** everywhere it's safe. whiptail menus already did this. calcurse: Esc quits (keys: generic-quit gains ESC, cancel moved to ^Q; confirmquit off, periodic save 1 min). newsboat: `bind-key ESC quit`. w3m: `browse` = `esc-wrap` (a lone Esc goes back a page, and quits on the first page). robot-console: Esc sends EOF. gtypist and the synth already did this.
- **Search key = main menu**: `homekey` (root service; config/homekey/ to /usr/local/sbin + /etc/systemd/system). Editors (Ghostwriter, LibreOffice, TeXstudio, WordGrinder) get Ctrl+Q, so their save prompts still appear. Anything else the menu started gets SIGTERM, then SIGKILL; tmux sessions are only detached. The ~/.cache/go-home flag unwinds the menus; SIGUSR1 interrupts `pause`.
- Ghost Synth showed a black screen in cage: SDL waited for libdecor. Fixed with SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR=0, and pygame.display/font.init instead of pygame.init (so the mixer doesn't grab ALSA).

### Function keys and drum machine (2026-12-09)
- **Top row**: hwdb `config/homekey/61-chromebook-peppy.hwdb` (the machine reports itself as GOOGLE Peppy, so the stock Acer entry doesn't match) maps F1–F10 to Chromebook keys. `homekey` gives them jobs:
  - Back = Esc; Forward = Enter (not in editors or terminals); Overview = main menu.
  - Refresh: reloads feeds and pages, and runs the build in TeXstudio. Full screen: Ghostwriter F11, LibreOffice Ctrl+Shift+J.
  - Brightness and volume/mute work everywhere.
  - Search + top-row key = F1–F10.
  - The daemon picks up keyboards plugged in later.
- **Power key**: logind ignores it (`config/homekey/power-key.conf`). homekey backs up and powers off when it is held 3 s. The hold is timed on the keyboard device, which reports real press/release; the ACPI "Power Button" device reports every press as an instant tap, so it is ignored. A tap does nothing.
- **Menu status line**: shows the volume and a key hint.
- **Ghost Synth drum machine**:
  - Modules: drumkit, kits, presets, grooves, sequencer, drum_ui, widgets. See `ghost_synth/INTERFACE.md`.
  - Content: 7 synthesised kits, 20 patterns and 7 arrangements. Levels: Arranged, Auto (follows playing) or fixed. Also fills, Surprise me (Euclidean), 12 save slots and Song mode.
  - Tests:
    - Offline renders: no clipping (a drum-bus compressor was added; default level 0.5).
    - Live headless run: about 42% of one core including drawing, and timing correct.
  - Not tested on the real speakers and touch screen.
- **Sound card order** (found after the first reboot): HDMI and PCH (the speakers) swap card numbers between boots. `/etc/asound.conf` (config/system/asound.conf) makes the default device dmix on PCH, and every amixer call now uses `-c PCH`. pyo ignored the ALSA default and opened an HDMI device, so engine.py now picks the "default" device by name (`output_device()`).
- Synth volume = system volume (sysvol.py): the −/+ buttons and the keys change the same Master; tap Vol to mute. The drum level is labelled "Drums N%".
- **Offline Wikipedia fix**: kiwix-serve's front page needs JavaScript ("cannot be accessed if JavaScript is not enabled" in w3m). `wiki()` now asks for a search and opens `/search?content=BOOK&pattern=…` directly. An empty search opens ~/.cache/wiki-start.html (`wiki_page`: a search form, the main page `/content/BOOK/`, and `/random?content=BOOK`).
- **Offline Wikipedia reader** (replaces w3m for Wikipedia): `wiki-reader` launches `~/.local/lib/wiki_reader`, a PyQt6 WebEngine app in cage. Package installed: python3-pyqt6.qtwebengine.
  - Features: title suggestions as you type (kiwix `/suggest`), full-text search, a Contents panel, saved and recent articles on the home page, Dark/Sepia/Light themes, text size, and internet links blocked.
  - Lists are drawn inside the window, because cage misplaces pop-up windows.
  - Memory: about 480 MB for the reader. kiwix-serve's 526 MB RSS is mostly the memory-mapped ZIM file.

## Calculator, ghost theme and the full test pass (2026-12-09)
- **Calculator** (`calc`, Organise → Calculator): ~/.local/lib/calculator (pygame in cage).
  - Big touch keypad (5 x 8) with scientific functions, plus typing.
  - A live answer shows as you type; Ans and a tape of past answers (tap one to reuse it); Degrees/Radians.
  - A safe parser (no eval), with plain-English errors such as "Can't divide by zero".
- **Ghost theme**: ~/.local/lib/ghost_art draws the boot-screen ghost as SVG in six moods.
  - Used in the calculator, the synth (Play, Ambient and the drum strip) and the Wikipedia reader's home page.
  - A text ghost appears in the menu header, the tmux status line and the w3m start page.
- **Fixes from testing every menu entry as a user** (off-screen: a hidden tmux copy of the menu, plus headless cage with `wtype` for apps):
  - **Menu letters:** whiptail ignores case, so **T** opened the Typewriter. The main menu now uses unique letters: d = Dictionary & tools, r, o, p, c, s.
  - **PubMed links** (newsboat "o") showed "Cookies must be enabled": PubMed needs JavaScript. `browse` now turns them into a readable abstract page (`pubmed-page`, NCBI efetch, no personal details sent), with links to free full text and the DOI. w3m cookies are now on.
  - **newsboat:** the newest articles are now at the top (`article-sort-order date-asc`).
  - **Ghostwriter live spell check did nothing:** KDE Sonnet had no language. Fixed with ~/.config/KDE/Sonnet.conf (en_US); setup-writing-machine now writes it.
  - **TeXstudio toolbar icons were broken:** installed `qt6-svg-plugins` (also in setup).
  - **Wikipedia reader:** "/" typed into the already-focused search box; a leading "/" is now ignored.
  - **Back up now** reports plainly: all safe on the mini (checked with `git ls-remote`), the mini unreachable, or the push not finished.
  - **Writing stats** start from the first day of use, not three weeks of zeros.
  - **w3m start page:** the key hints are corrected (Esc = back), and Wikipedia points to the new reader.
- **Still to confirm on the real screen:** in LibreOffice, with unsaved changes, Ctrl+Q (or the Search key) should show a "Save changes?" box. In the off-screen test the box was invisible but held the keyboard, so on real hardware it needs a look.
- **Test tools installed:** `wtype` and `wlrctl` (simulated typing and clicks for headless cage tests). Simulated pointer clicks don't reach apps in headless cage, so touch was tested by sending touch events in-process.

## Documentation for Claude on the Chromebook (2026-12-09)
- ~/CLAUDE.md (home/CLAUDE.md): an overview and the golden rules (firmware, backups, never type on tty1, SSH key limits,
  2 GB RAM, ask first, log changes). It imports three reference files, so they load in every session:
  - ~/docs/system.md: hardware, disks, boot, power, homekey keys, network, sound, services and timers, and every file changed under /etc.
  - ~/docs/software.md: every app and launcher, where settings and data live, shared code, packages, setup scripts, logs.
  - ~/docs/changing-things.md: how to add menu entries, Esc/Search conventions, testing without the real screen,
    protecting George's app state while testing, lessons learned, a troubleshooting table.
- New test tools: `offscreen` (hidden headless cage + wtype + grim) and `test-menu` (hidden tmux copy of the menu).
- ~/CHANGES.md: Claude on the Chromebook logs its changes here, for copying back to this master copy.

## Lock, lid, radio, daily card, drawing, world map, synth recording (2026-12-09)
- **Lid:** closing turns the screen off; opening turns it on (homekey watches the "Lid Switch"). The machine keeps running.
- **PIN lock** (`ghost-lock`, config/homekey/): a ghost asks for the PIN on tty8 at start-up and when the lid
  closes, but only once a PIN is set (System > Lock & PIN). Forgotten PIN: `ssh george@chromebook.local 'sudo ghost-lock --remove'`.
- **Backups on the mini:** the backup repo already refuses deletions and history rewrites (receive.denynonfastforwards, denydeletes).
- **Radio** (Play > Radio, `radio`): 17 stations; plays on while you write; shown in the menu header.
- **The ghost's day** (main menu g, `ghost-today`): word of the day, on this day (offline Wikipedia), a prompt, a quote.
- **Ghost companion:** the menu ghost's face and line follow today's words, the streak and the hour; it celebrates the daily goal.
- **Drawing pad** (Play > Drawing pad, `drawpad`): finger painting, saved to ~/writing/drawings.
- **World map** (Play > World map, `world-map`): Natural Earth map with zoom and pan (borders, states, rivers, roads,
  railways, built-up areas, shaded terrain, sea depths, glaciers, seas, mountain ranges, peaks with heights, airports); location from the USB GPS
  (Arduino + Adafruit PA6H on /dev/ttyACM0, 115200 baud) or estimated from the internet address.
- **Synth:** Record (WAV to ~/music/recordings) and Loop (repeats what you played, in time with the drums).
- **Wikipedia:** pictures for the most-read articles (top_maxi, 7 GB; the full illustrated 119 GB edition doesn't fit). White flash between pages: the first fix (2026-12-09) never ran (a <style> cannot be added before the page has elements); now the whole reading style is a constructed stylesheet (adoptedStyleSheets) set when each page is created, checked dark at the first drawn frame.
- **Removed:** the games (frotz, bastet, nsnake, ninvaders, moon-buggy, bsdgames, stockfish).
- **Using the built-in hardware** (2026-12-09): the C720P has a 720p webcam, a microphone, Bluetooth, temperature and
  battery sensors (no light or tilt sensor).
  - **Page scanner** (Dictionary & tools > Page scanner, `scanner`): hold a page up to the camera; it is outlined, taken
    automatically when still, straightened, cleaned and read offline (OpenCV + tesseract), saved to ~/writing/scans as
    Markdown with the page picture. Tested on synthetic camera photos: large print 100%, small print 96-99% held sideways.
  - **Sky tonight** (Play > Sky tonight, `sky`): offline star chart for your place and time (stars, constellations, Milky
    Way, planets, Moon phase); astronomy checked against Skyfield/JPL DE421 (a few arcminutes; rise/set within 2 min).
  - **Ghost Synth Mic mode:** tuner, hum a tune (notes appear; play, snap to scale, loop), clap tempo for the drums.
  - **Small touches:** the daily card gains SKY TONIGHT; the menu ghost warns about a low battery or a hot processor;
    System > About this machine (`machine-info`): battery health, temperatures, fan, storage, Wi-Fi, devices.
  - Privacy: the camera and microphone are only on while their app or mode is open; nothing goes online.
  - **Funny portraits** (Play > Funny portraits, `portraits`): came from an accident: the scanner, shown a face instead
    of a page, "straightened" the head and shoulders into a stretched pencil portrait. Kept unchanged as "Scanner warp",
    with Big head, Tiny head, Long face, Swirl, Wobble and Twins (face-tracked), live, and saved to ~/writing/portraits.

## TI-84 Link (2026-12-09)
- **TI-84 Link** (Organise > TI-84 Link, `ti84`): George's TI-84 Plus on USB, using the driver from the TI-84-plus project.
  - Screen & keys: the calculator's screen live and big, with a touch keypad (2nd, ALPHA) and keyboard typing.
  - Programs: on the calculator and in a library; a TI-BASIC text editor with checking, saving (~/writing/ti84, backed up),
    sending and running. 13 ready-made programs: prime factors, quadratic solver, Collatz, pi from darts, birthday puzzle,
    loan payments, lab helper (C1V1=C2V2, serial dilution, making a solution, half-life), guess my number, two dice,
    chaos game (Sierpinski, fern), spirograph, Roman numerals, snake.
  - Numbers & lists: A-Z and L1-L6 with summaries, charts and a line of best fit.
- **Calculator:** a TI-84 button sends the answer to the TI-84 or brings its numbers over.
- python3-usb and a udev rule (config/ti84/69-ti84.rules).
- Tested on the real calculator: all 13 programs run with the right answers. Fixes from that test: the driver no longer
  sleeps on the calculator's "please wait" replies (each key took 2.2 s); a key that sets a program computing counts as
  delivered; going home leaves a prompt (QUIT) or a Pause (ENTER); programs are sent from the home screen; reconnecting
  tries without a USB port reset first and backs off while a program runs (about 70 resets in an afternoon left the
  calculator's USB stuck until it was replugged). Chaos game stops by itself (1200 / 1000 dots); small text fixes.

## Ghost Graph (2026-12-09)
- **Ghost Graph** (Organise → Graphs, `graph`; ~/.local/lib/ghost_graph, see its INTERFACE.md): a graphing calculator in pygame/cage.
  - Typed lines: functions, `x = …`, polar, parametric with ranges `{0, 6π}`, points, shaded inequalities, and sliders for any
    other letter (drag, or ▶ to animate). A safe parser (no eval) compiles each line to numpy and to TI-BASIC.
  - Touch: drag, pinch zoom, tap to trace (x, y, slope); roots, highest/lowest points, crossings and y-intercepts are found
    numerically and marked; Area between two taps; Fit / Square / Home; a table of values.
  - Data: CSV/TSV/TXT tables anywhere in ~/writing, the TI-84's lists L1–L6, or 5 sample data sets; 8 fits (line,
    quadratic, cubic, exponential, power, log, logistic, Hill dose-response with EC50) with r²; Add to graph.
  - 16 examples (rose, spirograph, Lissajous, butterfly, Fourier square wave, bell curve, dose-response…). Save graph /
    Save picture (PNG with a legend, for documents) go to ~/writing/graphs, so they are backed up.
  - **To TI-84**: y = … lines go to Y1–Y9 and slider values to letters A–Z. Found on the real calculator: function variables
    are type 3 named "Y₁" (subscript digit); a function sent that way graphs when GRAPH is pressed on the calculator.
    Pressing GRAPH over USB made the calculator drop off USB until replugged, so the app asks you to press GRAPH.
  - Speed on the Celeron: 8–10 ms per frame while panning; special points for the square-wave example 270 ms one at a
    time, 26 ms vectorised. The app redraws only when something changes (twice a second when idle).
  - Tests: `--screenshot` (18 screens, temporary folder only), in-process touch/pinch/typing, and a hidden cage
    (`offscreen`) for typing, zoom and Esc. wtype sends `-k plus` as text only, so zoom works on the typed + and −.
- No new packages (python3-pygame, numpy and python3-usb were already installed).

## World map: OpenStreetMap street detail (2026-12-09)
- From zoom 8 the world map draws **OpenStreetMap** vector tiles (Protomaps basemap, PMTiles format) from the memory card,
  /media/library/maps: `world-z10.pmtiles` (3.8 GB: towns and roads everywhere), and full street detail (tile zoom 15:
  every street, building, park, road name and point of interest) for the US: `usa-lower48-z15` (19 GB), `alaska-z15`
  (1.3 GB), `hawaii-z15` (32 MB). Built from the Protomaps daily planet build of 2026-12-08 with `pmtiles extract`.
- No new packages: a PMTiles reader (pmtiles.py) and a vector-tile decoder (mvt.py) in plain Python + numpy. Decoding
  a layer's geometry in one numpy pass made it 4-5x faster than per feature; checked against a plain reference decoder
  (identical coordinates) and against the `pmtiles tile` command (identical bytes).
- Tiles decode on a thread; while they load the map shows a coarser tile magnified, then redraws. On the Celeron a new
  place is complete in 0.2-1.8 s (with a download running), redraws take 0.1-0.5 s, and one session peaks at 178 MB.
- Zoom now goes to 17 (street level) when the files are there; without the card the map works as before.
- Found on the way: the "approximate location" circle (25 km) was made as one picture, which at street zoom would need
  over 4 GB and crashed Python; now only the part on screen is drawn.
- Large files were fetched straight onto the card on the Chromebook with a temporary copy of the pmtiles tool (in /tmp,
  removed after), because the MacBook's disk was nearly full.
