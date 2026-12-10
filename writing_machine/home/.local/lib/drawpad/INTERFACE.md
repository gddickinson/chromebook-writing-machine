# Drawing pad: navigation map

Finger painting, full screen. Run: `drawpad` (cage); it runs `writing-backup` after closing.
`python3 main.py --screenshot /tmp/dp.png` draws with simulated fingers and tests undo, paper and save.

| File | Contents |
|------|----------|
| main.py | Entry point and the screenshot test |
| pad.py | `Pad`: tool bar (10 colours, sizes S/M/L, Eraser, Undo (20 steps), Paper dark/white, New, Save, Close), multi-finger strokes, autosave on close/New to ~/writing/drawings/drawing-DATE.png |

Keys: Ctrl+Z undo, Ctrl+S save, Esc closes (saving first). Uses ../ghost_art for the corner ghost.
