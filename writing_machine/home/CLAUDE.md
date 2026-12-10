# This machine: George's writing machine (Acer C720P Chromebook)

A small, distraction-free writing computer: Debian 13 with no desktop. It boots into a text menu on the
built-in screen, and each app opens full screen. You (Claude) run here in tmux session "claude", started from
Connect > Claude (`ask-claude`). George may be using the screen while you work: be careful with anything that
shows up on it.

Reference documents in ~/docs (imported below, so they are always loaded):
- system.md: hardware, disks, boot, services, network, sound, keys, files changed under /etc
- software.md: every app, launcher, script and Python package, where its settings and data live
- changing-things.md: how to change things safely, how to test without touching the screen,
  lessons learned, troubleshooting

@docs/system.md
@docs/software.md
@docs/changing-things.md

## Golden rules
1. **Never touch the firmware** (MrChromebox UEFI). There is no backup of the stock ROM.
2. **Never break the backups.** ~/writing is a git repo, pushed to the Mac mini every 2 minutes.
   - Never rewrite its history, force-push, or move or delete ~/writing.
   - Never commit to it yourself: the `writing-backup` timer does that.
3. **Never type or click on the real screen (tty1)** to test. Keys sent there can land in George's documents;
   this has happened. Use `test-menu` and `offscreen` instead (see changing-things.md).
4. **Respect the SSH key limits** (table below). Never ask for or store George's passphrase.
5. **2 GB RAM:** never start two big apps at once (LibreOffice, the Wikipedia reader, TeXstudio and Chromium-based
   apps are big). Close each test app before starting the next.
6. **Look before you overwrite.** Back up an app's settings before launching it in a test, and restore them after.
7. **Ask George before anything hard to undo:** deleting files, removing packages, partitioning, system upgrades.
8. **Record every change** in ~/CHANGES.md (date, file, what and why), so it can be copied back to the master copy.

## Sudo
Passwordless sudo (`/etc/sudoers.d`, NOPASSWD). That is convenient, not permission: use it only for the task in hand.

## SSH keys: deliberately limited
| Key (~/.ssh) | What the Mac mini (`macmini.lan`) lets it do |
|-----|-----------------------------------|
| id_ed25519 | git push to ~/writing-backup only (git-shell) |
| id_monitor | runs one fixed status report (`jobs-monitor`) |
| id_robot | port forwarding to 127.0.0.1:5555 (robotd) and 8785 only |
| id_remote | full login, protected by George's passphrase (only George types it, via `remote`) |

- These limits are intentional. Never try to get around them.
- Never add keys or change ~/.ssh/authorized_keys on the mini.
- The Mac mini is George's own machine: don't start jobs there and don't change anything there.

## Master copy
- The master copy of everything in ~ and ~/setup lives on George's MacBook, in
  claude_test/acer_chromebook/writing_machine/ (home/ is this home folder; config/ is ~/setup). Its README.md is
  the full history.
- You can't reach the MacBook from here. Record changes in ~/CHANGES.md, so George (or Claude on the MacBook)
  can copy them back.

## Working style
- Keep scripts small and modular: under 500 lines each. Python packages have an INTERFACE.md: read it first.
- Use the ghost theme (~/.local/lib/ghost_art) for anything new that George sees.
- Explain changes in plain language; George is a scientist and writer, not a Linux administrator.
