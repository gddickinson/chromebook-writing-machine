# Ghost map: navigation map

A world map that shows where you are: from a GPS receiver on USB (NMEA at 115200 baud, /dev/ttyUSB* or
/dev/ttyACM*; george must be in the `dialout` group), otherwise an estimate from the internet address.
Run: `world-map` (cage, full screen). `python3 main.py --screenshot /tmp/map` draws four test screens.

| File | Contents |
|------|----------|
| main.py | Entry point; `FakeLocator` and the screenshot test |
| ui.py | `MapScreen`: buttons (Where am I, −, +, World, Close), drag / pinch / double-tap / wheel / keys, cached map picture, the ghost marker, status line, scale bar |
| mapdraw.py | Colours, `View` (Web Mercator view: zoom, pan, to_screen), `Layers` (lazy-loads the npz files), `render()` (sea-depth bands, land, glaciers and ice shelves, built-up areas, lakes, shaded relief, then railways, roads in 3 weights, rivers, state lines, borders, labels; label images cached in `_TEXT`), `_detail_rings` (layers whose features each have their own zoom threshold), `clip_polygon` (keeps zoomed-in drawing fast), `detail(zoom)` level of detail |
| relief.py | `Relief`: shaded relief from relief.npz (4 sizes, chosen by zoom), sampled bilinearly at half resolution, multiplies only land-coloured pixels; `strength(zoom)` |
| location.py | `parse_nmea` (RMC/GGA with checksum), `Locator` (GPS thread scanning serial ports, IP fallback via ipapi.co cached 6 h in ~/.cache/ghost_map/ip.json), `fix()` |
| build_data.py | Run on the MacBook: Natural Earth GeoJSON + SR_50M raster -> ~/.local/share/ghost_map/*.npz (40 MB): 3 levels of detail, roads, rail, urban, glaciers, ice shelves, sea depths 200/2000/4000/6000 m (all simplified), places, labels.npz (states, seas, mountain ranges/deserts, peaks, airports by IATA code), relief.npz |

Data: Natural Earth (public domain), 110m / 50m / 10m. Labels, most important first: countries (land_50), seas,
states (before towns when zoomed out), cities (places.npz by rank), mountain ranges and deserts, peaks with heights.
Only labels that fit entirely on screen are drawn. Redraw: 0.2-0.8 s on the Celeron; up to about 200 MB of memory. Keys: arrows, + / −, Space = where am I, W = world, Esc closes.
