# TI-84 Link: navigation map

Full-screen pygame app for George's TI-84 Plus (monochrome, OS 2.55) on USB. Launch: `ti84` (Organise > TI-84 Link).
Needs python3-usb and the udev rule /etc/udev/rules.d/69-ti84.rules (setup: config/ti84/). Log: ~/logs/ti84.log.
`python3 main.py --screenshot /tmp/x` renders every screen with a pretend calculator (no display, no TI-84 needed).

| File | Contents |
|------|----------|
| main.py | `App`: top bar tabs (Screen & keys, Programs, Numbers & lists, Close), toasts, the editor; Esc goes back, then closes |
| link.py | `Link` thread: owns the USB connection; `do(fn, done)` jobs, `keys()`, `run_program()`, screen polling (`mirror`), `state` |
| mirror_ui.py | `MirrorScreen`: live LCD (7x), touch keypad with 2nd/ALPHA, keyboard typing, Save picture (~/writing/ti84/screens) |
| keypad.py | `ROWS` (TI-84 keypad layout: label, key, 2nd, alpha), `TYPED` (Chromebook keys -> calculator keys) |
| programs_ui.py | `ProgramsScreen`: programs on the TI-84, the library, open/run/copy/delete/send/new |
| editor_ui.py | `Editor`: TI-BASIC text editor, command palette, Check, Save (Ctrl+S), Send, Send & run |
| library.py | `load()`, `save()`: ready-made programs (~/.local/share/ti84link/programs) and George's (~/writing/ti84, backed up) |
| vars_ui.py | `VarsScreen`: A-Z and θ, lists L1-L6 with summary, chart, histogram, L2-vs-L1 fit; tap a number -> calculator tape |
| tape_bridge.py | `add(label, value)`: puts a number on the Chromebook calculator's tape (calculator/history.py) |
| theme.py | colours, `Fonts`, `button`, `text`, `wrap`, `lcd_surface`, `Bar` |
| fake.py | `FakeCalc` and `screenshots()` for --screenshot |
| ti84/ | the USB driver (from claude_test/TI-84-plus on the MacBook, extended) |

ti84/ package:
| File | Contents |
|------|----------|
| transport.py | DUSB raw and virtual packets (`Transport`); `_find` uses system libusb on Debian |
| calc.py | `Calc`: `screen()` (64x96 0/1 array), `key(*names)`, `list_vars`, `get_var`, `send_var`, `delete_var`, `launch_by_name`, `get_real`/`set_real`, `get_list`/`set_list` |
| keys.py | `KEYS`: key name -> TI-OS key code (all checked on the real calculator 2026-12-09) |
| tokens.py | TI-BASIC token table (one- and two-byte) as typeable text |
| basic.py | `compile_basic(text)` (notes `# `, negative sign, misspelt-command check, `BasicError.line`), `decode(data)` |
| values.py | real numbers and lists <-> floats; `var_name` (L1 -> L₁), `show_name`, `fmt`, type numbers |

Link facts (each cost time once): connecting resets the USB port (about 2.4 s); the calculator answers only at the home
screen, a menu, or a program's Input/Pause, not while a program computes; after starting a program the session ends
(reconnect); a command sent too soon after an ack stalls (60 ms pause in transport); the TI-84 switches itself off after
a few idle minutes and then vanishes from USB. A remote key press sends the key's result, so 2nd/ALPHA functions have
their own codes; ON can't be pressed remotely.

Flow: main -> link (thread) -> ti84.calc -> ti84.transport; screens -> link.do(...) callbacks on the UI thread.
The Chromebook calculator's TI-84 button (calculator/ti_panel.py) uses ti84/ directly, connecting per action.
