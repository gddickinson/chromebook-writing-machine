# Ghost Graph: navigation map

Full-screen pygame graphing app in cage. Launch: `graph` (menu: Organise → Graphs). Log: ~/logs/graph.log.
`python3 main.py --screenshot /tmp/x` renders 18 screens without a display; it never touches ~/writing or the
saved state (everything points into a temporary folder).

What you can type in a line (entries.py): `y = x^2 − 3`, `sin x`, `x = 3`, `x = y^2`, `r = 2sin(3θ)`,
`(cos 3t, sin 2t)`, `(1, 2), (2, 4)`, `y < x^2`, `x ≥ 1`, `a = 2`. Ranges for t, θ (or x) at the end: `{0, 6π}`.
Any other single letter (a, b, k, K...) is a parameter and gets a slider (drag, or ▶ to animate).

| File | Contents |
|------|----------|
| main.py | Entry point; puts ../ghost_art on sys.path; `--screenshot PREFIX` |
| app.py | `App`: top bar (Graph, Table, Data, Examples, To TI-84, Close), screens, event routing (touch, pinch, mouse, keys, text), redraw only when needed, state save |
| expr.py | `compile_expr(text)` -> `Expr`: safe parser (no eval) to a numpy function, plus `.ti` (the same formula as TI-BASIC text, or None); `split_top`, `ExprError` |
| entries.py | `parse_entry(text)` -> `Parsed` (kind: function, xfunction, polar, parametric, points, region, slider; params; range); `domain()` |
| model.py | `Entry` (a formula or a data set), `Graph` (entries, sliders, window; `env()`, `sync_sliders()`, JSON), `COLOURS` |
| view.py | `View` (world <-> screen, pan, zoom, square, standard), `draw_grid` (1-2-5 grid, axes, numbers) |
| curves.py | `sample()` (pieces, broken at gaps and asymptotes), `draw_entry()`, `draw_region()` (shading), `draw_data()`, `eval_function()` |
| analysis.py | `special_points()` (roots, highest/lowest, crossings, y axis; all refined together with numpy), `slope()`, `area()` (Simpson), `nearest()` (tracing) |
| fit.py | `fit(kind, xs, ys)` -> `Fit` (formula, r², note): linear, quadratic, cubic, exponential, power, log, logistic, hill; `summary()` |
| data.py | `find_files()` / `load_table()` (CSV/TSV/TXT under ~/writing), `TIReader` (TI-84 lists L1-L6 on a thread) |
| ti_send.py | `plan(graph)`, `TISender`: y = … lines to the TI-84 as Y1..Y9 (type 3, names "Y₁"...), slider values to letters A-Z |
| widgets.py | ghost theme from ../ti84link/theme.py, plus `TextField`, `Slider`, `Toast`, `fit_text` |
| entry_panel.py | `EntryPanel`: the lines list (tap to type, dot = show/hide, × = remove), sliders, maths keys |
| plot_area.py | `PlotArea`: draws the graph; drag, pinch, wheel, + − Home Square Fit Points Area; trace; area; picture legend |
| table_view.py | `TableView`: table of values (Start, Step, Earlier/Later, drag) |
| data_view.py | `DataView`: sources (samples, files, TI-84), x/y columns, summary, fits with preview, Add to graph |
| gallery_view.py | `GalleryView`: examples and saved graphs as cards with pictures; Save graph / Save picture / New graph |
| examples.py | `GALLERY` (16 ready-made graphs) and `DATASETS` (5 sample measurements, each suiting one fit) |
| store.py | ~/writing/graphs/NAME.json and NAME.png (backed up); last graph in ~/.local/share/ghost_graph/last.json |

Flow: main -> app -> entry_panel / plot_area / table_view / data_view / gallery_view -> model -> entries -> expr;
drawing via view + curves; points via analysis; fits via fit; TI-84 via ti_send and data (../ti84link/ti84 driver).

Facts (each cost time once):
- TI-84 functions: send as variable type 3 named "Y" + subscript digit ("Y₁"); plain "Y1" is refused (error 0x0e),
  an empty Y₁ reads as error 0x06. Sent functions graph when GRAPH is pressed on the calculator. Pressing GRAPH over
  USB kept the calculator busy, and it then dropped off USB until replugged, so the app never presses keys.
- wtype (offscreen tests) sends `-k plus` as text only, with no key press; the app zooms on the typed + and − so
  real keyboards and tests behave the same.
- In tests, `pgrep -f ghost_graph` over ssh matches the ssh command itself: check `pgrep -x cage` instead.
- Finding special points one at a time in Python took 270 ms for the square-wave example on the Celeron; the
  vectorised refinement takes 26 ms. Points also wait until panning or a slider stops (0.3 s).
