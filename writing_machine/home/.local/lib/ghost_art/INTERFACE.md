# Ghost art: navigation map

The writing machine's ghost (same design as the boot screen), shared by the apps.

| File | Contents |
|------|----------|
| art.py | `ghost_svg(height, mood)`: the ghost as SVG text. Moods: happy, calm, surprised, sleepy, wink, sad |
| pygame_ghost.py | `ghost_surface(height, mood, alpha)` (cached) and `draw_floating(...)` (gently bobbing) for pygame |

Used by: calculator (title bar and display: reacts to answers and errors), ghost_graph (title bar), ghost_synth (Play corner, Ambient
drifting ghost, drum strip ghost hopping on the beat), wiki_reader (home page, floating). Apps add this folder
to sys.path. The menu header and the tmux status line use a small text ghost instead.
