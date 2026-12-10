# System: hardware, boot, services and what was changed under /etc

## Hardware
- Acer C720P Chromebook (board **Peppy**): Celeron 2955U (2 cores), **2 GB RAM** (soldered), 1366x768
  **touchscreen**, Intel HD graphics (i915), Wi-Fi `wlp1s0`, Chromebook keyboard (no Caps Lock and no F-keys: a
  Search key and a top row of special keys).
- Firmware: MrChromebox UEFI Full ROM (`MrChromebox-2609.3`). The write-protect screw was removed. **There is no backup of the stock ROM.**
  Never flash or change it.
- Disks:
  | Device | Size | Use |
  |---|---|---|
  | sda1 | 1 GB vfat | /boot/efi |
  | sda2 | 109 GB ext4 | / (the internal M.2 SATA SSD) |
  | sda3 | 1.9 GB | swap |
  | sdb1 | 119 GB ext4, label `library` | memory card, mounted at /media/library (`nofail`: the machine boots without it) |
- /media/library/wikipedia holds `wikipedia_en_all_nopic_2026-06.zim` (52.7 GB, all articles, no pictures) and
  `wikipedia_en_top_maxi_2026-09.zim` (7 GB, the most-read articles with pictures). Both checksum-verified.
  The full illustrated edition (119 GB) does not fit on the card.
- /media/library/maps holds OpenStreetMap map files for the world map (Protomaps basemap, PMTiles): world-z10.pmtiles
  (3.8 GB), usa-lower48-z15.pmtiles (19 GB), alaska-z15.pmtiles (1.3 GB), hawaii-z15.pmtiles (32 MB); built
  2026-12-08. Nothing else uses them; they can be replaced by newer extracts (~/logs/map-download.log: how they were
  fetched). About 39 GB of the card is still free.
- Webcam: "HD WebCam" (USB 1bcf:2c67) at /dev/video0, up to 1280x720 (YUYV, about 8 frames a second; MJPG only to 640x480).
  Used only by the Page scanner, while it is open.
- Microphone: internal mic and the headphone-jack mic on card PCH (ALC283). Capture is **off** by default; Ghost Synth's
  Mic mode switches it on (Capture 40, Internal Mic Boost 1) and back off when it closes. Record with
  `arecord -D plughw:CARD=PCH,DEV=0` (`dsnoop` only offers S32_LE).
- Bluetooth: Foxconn/Atheros controller (hci0, works, unused). No light sensor, no tilt sensor, no keyboard backlight.
- Sensors: processor temperature (thermal zone `x86_pkg_temp`, also coretemp), board temperatures and the fan (cros_ec hwmon).
  `pch_haswell` always reads 90 °C: ignore it. Battery health: `machine-info` (2026-12-09: 73% of design, 123 cycles).
- TI-84 Plus calculator (George's, USB 0451:e003) when plugged in and switched on; it switches itself off after a
  few idle minutes and then disappears from USB. /etc/udev/rules.d/69-ti84.rules (plugdev) lets apps open it without root.
- USB GPS (George's, from the pynav project): an Arduino with an Adafruit PA6H GPS, /dev/ttyACM0, NMEA at 115200 baud
  (plus a few lines of debug text). george is in the `dialout` group so programs can read it.

## Operating system
- Debian 13 (trixie), kernel 6.12, amd64. No desktop, no display manager, no X session.
- Hostname `chromebook` (reachable as `chromebook.local` via avahi). Time zone America/Chicago. Locale en_US.UTF-8.
- `unattended-upgrades` installs Debian security updates automatically.

## Boot and login
- GRUB: hidden menu, 1 s timeout, `quiet splash loglevel=3`. The i915 driver is in the initramfs, for the splash.
- Boot splash: Plymouth theme **ghost** (/usr/share/plymouth/themes/ghost; the source is in ~/setup/plymouth-ghost).
  After changing it, run `sudo update-initramfs -u`.
- tty1 logs in automatically as george: `/etc/systemd/system/getty@tty1.service.d/autologin.conf`.
- ~/.bash_profile runs `writer-menu` on tty1, unless `~/.no-autowrite` exists or Wayland is already running.
  Typing `menu` at a prompt reopens it.
- To restart the menu (for example, after editing menu code): `sudo systemctl restart getty@tty1`. Do this only
  when George is sitting in the menu with no app open (check `pgrep -af whiptail` and that no app is running).
- Console font: Terminus Bold (/etc/default/console-setup). tty1 is 170x48 characters.

## Power
- Lid close: logind ignores it (`/etc/systemd/logind.conf.d/lid.conf`), so the machine keeps running. Sleep, suspend
  and hibernate targets are masked: the machine is meant to stay on.
  - `homekey` watches the "Lid Switch": closing turns the backlight off (`bl_power` = 4), opening turns it on again.
  - If a PIN is set, closing also starts the PIN lock (below).
- Power key: logind ignores it (`power-key.conf`). **Holding it for 2.8 s** makes `homekey` run `writing-backup`, then power off.
  - Why on the keyboard device: the C720's ACPI "Power Button" device reports an instant press+release, so a hold can only be timed
    on "AT Translated Set 2 keyboard", which reports the real hold.
  - A single press does nothing (an earlier version shut down on one press).

## PIN lock: `ghost-lock` (root)
- /usr/local/sbin/ghost-lock (master copy config/homekey/), run by `ghost-lock.service` at start-up and by homekey when the lid
  closes. It only runs if /etc/ghost-lock/pin exists (PBKDF2 hash, mode 0600). No PIN is set until George sets one (System > Lock & PIN).
- It switches to tty8, locks VT switching, draws a ghost and asks for the PIN.
  - 5 wrong tries cost a 30 s wait.
  - The right PIN switches back to tty1, where everything is still running. /run/ghost-lock.pid exists while locked.
  - While locked, homekey ignores Search and the top-row keys, except brightness and volume.
- `sudo ghost-lock --set-pin` (PIN on stdin), `--remove`, `--status`. **Forgotten PIN:** from the laptop,
  `ssh george@chromebook.local` then `sudo ghost-lock --remove`, then `sudo systemctl stop ghost-lock`.
- Redraws every second (the clock ticks). When the lid opens, homekey sends it SIGUSR1 and it repaints fully
  (switches tty8 -> tty9 -> tty8).
- Tested by George on 2026-12-09: the lid lock works. The first version showed a blank screen (a bug, since fixed).

## Keys: `homekey` (root service)
- `/usr/local/sbin/homekey` (Python + evdev; master copy config/homekey/), run by `/etc/systemd/system/homekey.service`
  (Restart=always). It reads the keyboard (rescanning every 5 s) and types through a uinput device
  "homekey-typist".
- **Search key** (tap) = go to the main menu from anywhere.
  - Editors (ghostwriter, soffice.bin, texstudio, wordgrinder) get Ctrl+Q, so they can ask to save.
  - Other apps are closed (TERM, then KILL). kiwix-serve is kept.
  - Then it creates ~/.cache/go-home and sends SIGUSR1 to the menu, which unwinds its submenus.
- **Top row** (hwdb `/etc/udev/hwdb.d/61-chromebook-peppy.hwdb`, scancodes 0x3b-0x44): Back (sends Esc),
  Forward, Refresh, Full screen, Overview (= menu), brightness down/up, mute, volume down/up.
  homekey handles volume (amixer -c PCH) and brightness (/sys/class/backlight/intel_backlight).
- **Search + a top-row key** = F1 to F10.
- After editing the hwdb: `sudo systemd-hwdb update && sudo udevadm trigger`. After editing homekey:
  `sudo systemctl restart homekey`.

## Network
- Wi-Fi through ifupdown + wpa_supplicant (/etc/network/interfaces). NetworkManager is **not** used.
  The Wi-Fi password is in those files: never print or copy it.
- sshd is on, key login only. George's laptop and the mini log in as george.
- Bluetooth service enabled (not used much).

## Sound
- Two sound cards: HDMI and **PCH** (speakers and headphones). **Their numbers swap between boots**, so always refer to the card by name:
  - /etc/asound.conf: the default PCM is `dmix:CARD=PCH` (several programs can play at once), and the default control is card PCH.
  - Always `amixer -c PCH ...` (Master, Speaker, Headphone). Never use a card number.
  - pyo (the synth) ignores the ALSA default: ghost_synth/engine.py picks the "default" device by name.
- No PulseAudio or PipeWire.

## Services and timers
| Unit | Kind | What it does |
|---|---|---|
| homekey.service | system | keys (above) |
| getty@tty1 (autologin drop-in) | system | the menu on screen |
| ssh, avahi-daemon, wpa_supplicant, cron, anacron | system | standard |
| writing-backup.timer | user, every 2 min | `writing-backup`: wordcount update, git commit of ~/writing, push to the mini; log ~/logs/writing-backup.log; time of last push in ~/.cache/last-backup |
| jobs-monitor.timer | user, every 5 min | `jobs-monitor`: read-only status of the Mac mini (id_monitor) -> ~/.cache/mini-status.txt, mini-line.txt, job-alerts.txt |
| foot-server | user | foot terminal server |
| radio | user, transient | made by `radio play` (systemd-run, Restart=on-failure): mpg123 playing a stream |
| ghost-lock.service | system | the PIN lock (above) |

User units are in ~/.config/systemd/user. Check them with `systemctl --user status writing-backup.timer`.
kiwix-serve is **not** a service: `wiki-reader` starts it on demand (`setsid kiwix-serve -p 8090 ...`, localhost only).

## Files changed outside the home folder
- /etc/systemd/system/getty@tty1.service.d/autologin.conf
- /etc/systemd/system/homekey.service, /usr/local/sbin/homekey
- /etc/systemd/system/ghost-lock.service, /usr/local/sbin/ghost-lock, /etc/ghost-lock/pin (once a PIN is set)
- george added to the `dialout` group (GPS)
- /etc/udev/rules.d/69-ti84.rules (TI-84 USB access; master copy config/ti84/)
- /etc/systemd/logind.conf.d/lid.conf and power-key.conf
- /etc/udev/hwdb.d/61-chromebook-peppy.hwdb
- /etc/asound.conf
- /etc/default/grub, /etc/initramfs-tools/modules (i915), /etc/default/console-setup
- /usr/share/plymouth/themes/ghost
- /etc/fstab (the /media/library line)
- /etc/sudoers.d (NOPASSWD for george)
