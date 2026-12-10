# Changes made on the Chromebook

Changes made here (by Claude on this machine or by hand) that still need copying back to the master copy
on the MacBook (claude_test/acer_chromebook/writing_machine). One line each, newest last:

    YYYY-MM-DD  path  what changed and why

    2026-12-09  (MacBook)  lock, lid, radio, daily card, ghost companion, drawing pad, world map, synth Record/Loop,
                           illustrated Wikipedia, games removed: all made from the master copy, nothing to copy back.
    2026-12-09  (MacBook)  ghost-lock: screen looked blank (terminal size read as rows/cols instead of cols/rows, so
                           everything was drawn off the bottom). Fixed; also redraws every second, unblanks, and
                           repaints fully when the lid opens (homekey sends SIGUSR1). Ghost's cheek line evened up.
    2026-12-09  (MacBook)  world map: more detail (roads, railways, built-up areas, state, sea, mountain and peak labels).
    2026-12-09  (MacBook)  world map: shaded terrain, sea depths, glaciers and ice shelves, airports; faster labels.
    2026-12-09  (MacBook)  wiki reader: pages still flashed white. The early dark style failed silently (it ran before the
                           page had any elements). Now the full reading style is applied as a constructed stylesheet at page
                           creation (pages.py EARLY_CSS_JS); tested: dark at the first drawn frame on four articles.
    2026-12-09  (MacBook)  page scanner (new: ~/.local/lib/page_scanner, ~/.local/bin/scanner, menu Dictionary & tools > p):
                           webcam -> page found, straightened, cleaned -> tesseract -> ~/writing/scans/*.md + images.
                           Packages: python3-opencv, tesseract-ocr, -eng, -osd, v4l-utils (added to setup-extras).
    2026-12-09  (MacBook)  sky tonight (new: ~/.local/lib/ghost_sky, ~/.local/bin/sky, ~/.local/share/ghost_sky/sky.npz,
                           menu Play > k): offline star chart for the GPS / internet location; checked against Skyfield.
    2026-12-09  (MacBook)  Ghost Synth Mic mode (mic.py, mic_ui.py, test_mic.py; ui.py, recorder.py Looper.load, main.py
                           screenshots): tuner, hum a tune, clap tempo. Mic capture on only in Mic mode.
    2026-12-09  (MacBook)  ghost-today: SKY TONIGHT section. menu-extras.sh: ghost notices low battery / heat (CPU sensor
                           only), about_machine; ~/.local/bin/machine-info (System > a). Docs updated.
    2026-12-09  (MacBook)  "The ghost's day" said the memory card was missing when kiwix-serve simply wasn't running (it
                           only runs on demand). New ~/.local/bin/kiwix-start (from wiki-reader's code; wiki-reader uses it);
                           ghost-today calls it first. ghost-today had lost its executable bit in a copy: restored.
    2026-12-09  (MacBook)  writer-menu re-reads menu-sections.sh and menu-extras.sh before each choice (new entries such as Sky
                           tonight appeared only after a restart); Play line mentions the sky. Menu restarted on tty1 (idle).
    2026-12-09  (MacBook)  Funny portraits (page_scanner/funhouse.py, portrait_ui.py, main.py --portrait, ~/.local/bin/portraits,
                           Play > f, Portraits button in the scanner): from George's accidental "scan" of his face. Scanner
                           warp = the scanner's method unchanged; plus 6 face-centred styles. Package opencv-data. George's
                           first accident kept: writing/scans/images/scan-2026-12-09-1424-p1.jpg, upright copy in writing/portraits.
    2026-12-09  (MacBook)  Funny portraits, Scanner warp: a small mirrored camera inset (bottom right) shows the outline the
                           scanner found (green), live and on the photo, to help positioning. funhouse.scanner_warp now
                           returns (picture, corners).
    2026-12-09  (MacBook)  TI-84 Link (`ti84`, Organise > t; ~/.local/lib/ti84link): George's TI-84 Plus on USB. Live screen
                           and touch keypad, programs (on the calculator and a library) with a TI-BASIC editor, numbers
                           and lists with charts. Driver from claude_test/TI-84-plus, extended (full token table, all
                           keys, numbers and lists, run any program). 13 ready-made programs in ~/.local/share/ti84link;
                           yours in ~/writing/ti84. Calculator: TI-84 button (calculator/ti_panel.py). python3-usb
                           installed; /etc/udev/rules.d/69-ti84.rules (config/ti84/).
2026-12-09  ~/.local/lib/ti84link/ti84 (calc.py, transport.py), link.py
                           Fixes from testing on the real TI-84: no sleep on "please wait" replies (keys were 2.2 s);
                           CalcBusy when a key sets the calculator computing (not an error); leave_program (QUIT, or
                           ENTER past a Pause, reconnecting as needed) before running or sending a program; connect
                           without a USB port reset first, reset only every third try, back off while busy.
                           negotiate skips leftover packets; the USB gap while a program starts shows as busy, not
                           "unplugged". Checked on the calculator: run ROMAN from the app, answer by remote keys, read
                           the mirror (MCMLXXXIV); numbers sent and read back.
2026-12-09  ~/.local/share/ti84link/programs CHAOS, MONTEPI, BDAY
                           Chaos game stops by itself (remote keys can't reach a running program); label fixes.
    2026-12-09  (MacBook)  Ghost Graph (`graph`, Organise > g; ~/.local/lib/ghost_graph, INTERFACE.md): graphing calculator.
                           Formulas, polar/parametric, shading, sliders, trace, roots/peaks, area, table, data fits
                           (CSV in ~/writing, TI-84 lists, samples), examples, saves to ~/writing/graphs, To TI-84 (Y1-Y9).
                           menu-sections.sh: new Organise entry g. docs/software.md updated. No new packages.
    2026-12-09  (MacBook)  World map: OpenStreetMap street detail from the memory card (/media/library/maps/*.pmtiles,
                           Protomaps basemap; world to tile zoom 10, plus full detail for the US). New in
                           ~/.local/lib/ghost_map: pmtiles.py, mvt.py, osm.py, osmstyle.py, osmdraw.py, osmlabels.py;
                           mapdraw.py (switches to OSM from zoom 8, shared label placing), ui.py (redraws as tiles
                           arrive; zoom to 17; the "approximate" circle no longer crashes when zoomed far in), main.py
                           (--osm screenshots). docs/software.md and system.md updated. No new packages.
