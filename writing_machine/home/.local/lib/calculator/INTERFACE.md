# Calculator: navigation map

Full-screen pygame calculator in cage. Launch: `calc` (menu: Organise → Calculator).
Touch the keys or type (digits, + - * / ^ ( ) . ! %, letter names such as sin, sqrt, pi).
Enter or = works it out; Backspace deletes; Delete clears; Esc clears, then closes.

| File | Contents |
|------|----------|
| main.py | Entry point; puts ../ghost_art on sys.path; `--screenshot out.png` renders a test without a screen |
| ui.py | `Calculator`: layout, input (touch, mouse, keys), live preview, equals, Ans, Deg/Rad, the tape, drawing, the ghost |
| engine.py | `evaluate(text, degrees, ans)`: safe parser (no eval); `fmt(x)` result formatting; `CalcError` messages |
| keypad.py | `ROWS`: the 5 x 8 key layout (label, action, colour); `TYPED` symbol mapping |
| ti_panel.py | `TIPanel` (the TI-84 button): send the answer to a letter on a plugged-in TI-84; read its numbers and tap one to use it (uses ../ti84link/ti84, in a thread) |
| history.py | The tape: ~/.local/share/calculator/history.json (newest first, 100 kept) |

Flow: main → ui → engine (maths), keypad (layout), history (tape), ghost_art/pygame_ghost (the ghost).
