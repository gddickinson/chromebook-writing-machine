# Changing things safely

## Before you change anything
1. Read the relevant INTERFACE.md (Python packages) or the script's header comment.
2. Check what George is doing: `pgrep -af "whiptail|cage|ghostwriter|soffice|texstudio|wordgrinder"`.
   - If an editor is open, don't restart the menu or anything it depends on.
3. Back up any file you are about to overwrite (`cp f f.bak-$(date +%F)`), or keep a copy in /tmp.
4. Afterwards, add a line to ~/CHANGES.md: `YYYY-MM-DD  path  what changed and why`.

## Adding a menu entry
- Add a line to the right `menu_*` function in ~/.local/lib/wm/menu-sections.sh, plus a case branch.
- Use `msg`, `ask`, `sub` and `pause` from menu-lib.sh: they handle the Search key (go home) and Esc (back).
- **Tags must be unique ignoring case** within one menu: whiptail treats T and t as the same letter.
- Start graphical apps through a launcher in ~/.local/bin that runs `cage -s -- APP 2>>~/logs/APP.log`.
- Start web pages through `browse`, never plain w3m.
- Section and extras files (menu-sections.sh, menu-extras.sh) are re-read every time the main menu dispatches, so edits to
  them apply at once. Changes to writer-menu or menu-lib.sh need a restart: `sudo systemctl restart getty@tty1`, only when
  George is idle in the menu. Replace writer-menu atomically (write a new file, then `mv`): bash reads a running script as it goes.

## Keys: Esc = back, Search = home
Every screen should let Esc go back or exit. Ways to do that:
- newsboat: `bind-key ESC quit`;
- calcurse: ~/.config/calcurse/keys;
- w3m: `browse`;
- other terminal programs: `esc-wrap`;
- pygame and Qt apps: handle Escape themselves.

The Search key is handled centrally by homekey. If you add an editor, add its process name to EDITORS in
/usr/local/sbin/homekey, so it gets Ctrl+Q (and a chance to save) instead of being killed.

## Testing without touching the real screen
**Never send keys, clicks or touches to tty1 or the live cage.** Keys once typed into George's documents.
- **Menus and terminal programs:** `test-menu`:
  ```
  test-menu start                 # hidden copy of writer-menu in tmux session "mtest"
  test-menu keys 1.5 o Enter      # whiptail: letter moves the highlight, Enter opens
  test-menu keys 2 Escape         # check Esc goes back
  test-menu stop
  ```
  Don't open graphical entries from it: they would start cage. Avoid entries that change things (Typewriter
  opens WordGrinder in ~/writing; Power off).
- **Graphical apps:** `offscreen`:
  ```
  offscreen start t python3 ~/.local/lib/calculator/main.py   # run the app itself, not a launcher
  offscreen keys t "6*7"; offscreen keys t -k Return           # wtype syntax: -k KEY, -M ctrl q -m ctrl
  offscreen shot t -s 0.6 /tmp/t.png                          # then look at the PNG
  offscreen stop t
  ```
  - Launchers such as `wiki-reader` start their own cage, which shows black here. Start the app with the same environment instead.
  - The Qt apps need `QTWEBENGINE_CHROMIUM_FLAGS="--touch-events=enabled --renderer-process-limit=1"` for the reader.
  - Simulated clicks (wlrctl) don't reach apps in headless cage. Test touch inside the app: post pygame FINGERDOWN events to
    its handler (see how ~/.local/lib/calculator was tested), or call the Qt slots directly.
  - Several apps have a `--screenshot` mode (synth, calculator, wiki reader) that renders test screens.
- **Protect George's state while testing.** Apps remember things:
  - Ghostwriter reopens the last file: restore ~/.config/kde.org/ghostwriter.conf ([FileHistory] and [LastOpenedFile]).
  - LibreOffice: back up ~/.config/libreoffice first. If you must kill it, restore the backup, or George gets a recovery dialog.
    Remove /tmp/lu*.tmp afterwards.
  - TeXstudio saves the headless window size: back up and restore ~/.config/texstudio.
  - Calculator tape, wiki reader history, synth grooves: test with a temporary store (the screenshot modes do), or
    delete your test entries.
  - Never test editors on files in ~/writing: the backup timer commits them within 2 minutes. Use /tmp files.
- **One big app at a time** (2 GB RAM). Check `free -m`; close each test app before the next.

## Lessons learned (each cost time once)
- **Sound:** card numbers swap between boots, so always address the card by name (PCH). `defaults.pcm.card PCH` in asound.conf is
  invalid; use the pcm.!default and ctl.!default form that is there now.
- **pygame in cage** hangs on a black screen unless `SDL_VIDEO_WAYLAND_ALLOW_LIBDECOR=0`.
  - Use `pygame.display.init()` and `pygame.font.init()`, not `pygame.init()`, which grabs the sound card.
- **pyo** chooses its own output device: select "default" by name (ghost_synth/engine.py `output_device()`).
- **Pop-ups in cage:** Qt popups (QCompleter, QMenu) and xdg_popups are misplaced or fill the screen. Draw lists inside
  the window (wiki_reader/panels.py).
- **LibreOffice's "Save changes?" box** was invisible in a headless test but held the keyboard. On the real
  screen this hasn't been confirmed either way.
- **Power key:** only the keyboard device reports a real hold. The ACPI button sends instant taps. Logind's
  long-press setting never fires on this machine.
- **WordGrinder:** "Autosave is disabled" is its default.
- **Qt SVG icons** need qt6-svg-plugins (TeXstudio's toolbar was all broken images without it).
- **KDE Sonnet** (Ghostwriter's spelling) checks nothing until a language is set in ~/.config/KDE/Sonnet.conf.
- **PubMed's website** needs JavaScript (shows "Cookies must be enabled" in w3m). Use E-utilities instead (`pubmed-page`).
- **newsboat's** `article-sort-order date-asc` puts the newest at the top.
- **24-bit WAV** files from pyo offline renders must be read as 24-bit, not int16.
- **Microphone:** `dsnoop:CARD=PCH` refuses S16_LE (S32_LE only); use `plughw:CARD=PCH,DEV=0`. Capture starts switched off.
- **Temperature:** the `pch_haswell` sensor always says 90 °C; use `x86_pkg_temp` for the processor.
- **Camera tests:** never look at real camera pictures in a test (they show the room). The scanner has `--test` with a
  made-up page photo; check the real camera by frame counts only.
- **OCR at 720p:** a whole A4 page is only ~510 px across, so print under ~12 pt reads badly; sideways pages read well.
- **TI-84 tests:** a program you start stops the calculator answering until it waits for input; reconnect afterwards.
  Test keys by typing into a scratch program and reading it back, not by reading the MathPrint screen.
  At a Pause, QUIT goes unanswered and ENTER moves on; QUIT at a prompt ends the program and restarts the calculator's
  USB link. Don't reset the USB port on every reconnect: dozens of resets left it "not accepting address" until replugged.
  A running program can't be stopped over USB (only ON on the calculator), so library programs must end by themselves.
- **`pkill -f PATTERN` over ssh** can match its own command line and kill your shell. Use `pkill -x NAME`.

## Troubleshooting quick reference
| Problem | Look at |
|---|---|
| No sound | `aplay -l`; `amixer -c PCH sget Master`; /etc/asound.conf; ~/logs/synth.log |
| Keys (volume, Search) dead | `systemctl status homekey`; `journalctl -u homekey -n 50`; `sudo evtest` |
| Menu looks old after an edit | restart getty@tty1 (when George is idle) |
| App shows a black screen | its log in ~/logs; for pygame, the libdecor variable |
| Backups | `systemctl --user status writing-backup`; ~/logs/writing-backup.log; `git -C ~/writing status` |
| Wikipedia | is the card mounted (`findmnt /media/library`)? `pgrep -a kiwix-serve`; `curl -s 127.0.0.1:8090/catalog/v2/root.xml` |
| Mac mini status | ~/.cache/mini-status.txt; `jobs-monitor show` |
| Out of memory | `free -m`; close the big app; swap is 1.9 GB |
| Errors this boot | `journalctl -b -p err`; `systemctl --failed`; `systemctl --user --failed` |
| Touchscreen dead | dmesg shows `atmel_mxt_ts ... Resetting device` every ~5 s on every boot: that is normal here (seen since at least 2026-12-09, with touch working). `maxtouch.cfg` missing is harmless too |
| GPS not seen by the map | `ls /dev/ttyACM*`; `id -nG` includes dialout (log in again after usermod); the map says "waiting for satellites" indoors |
| Page scanner: no camera | `ls /dev/video*`; `v4l2-ctl --list-devices`; ~/logs/scanner.log; close other apps using the camera |
| Mic mode hears nothing | `amixer -c PCH sget Capture` (on while Mic mode is open); `arecord -l`; a headset in the jack takes over from the internal mic |
| Sky chart in the wrong place | ~/.cache/ghost_sky/place.json (last place); plug in the GPS or connect Wi-Fi |
| TI-84 Link says "plug in" | `lsusb | grep 0451` (nothing = the calculator is off or unplugged: press ON; `dmesg` says "not accepting address" = unplug and replug it); /etc/udev/rules.d/69-ti84.rules; ~/logs/ti84.log |
| Locked out by the PIN | from the laptop: `ssh george@chromebook.local 'sudo ghost-lock --remove; sudo systemctl stop ghost-lock'` |
