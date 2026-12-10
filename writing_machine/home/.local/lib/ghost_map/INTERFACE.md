# Ghost map: navigation map

A world map that shows where you are: from a GPS receiver on USB (NMEA at 115200 baud, /dev/ttyUSB* or
/dev/ttyACM*; george must be in the `dialout` group), otherwise an estimate from the internet address.
Run: `world-map` (cage, full screen). `python3 main.py --screenshot /tmp/map` draws the test screens (plus six
OpenStreetMap ones with `--osm` or GHOST_MAP_TILES=folder).

Two kinds of data:
- **Natural Earth** (~/.local/share/ghost_map/*.npz, 40 MB): the whole world up to zoom 8, and everything when the
  memory card is missing.
- **OpenStreetMap** (Protomaps basemap, *.pmtiles in /media/library/maps on the memory card): from zoom 8 on,
  streets, buildings, parks, water, places, road names and points of interest. world-z10.pmtiles (3.8 GB, whole
  world to tile zoom 10: towns and roads) and, with every street and building (tile zoom 15), usa-lower48-z15
  (19 GB), alaska-z15 (1.3 GB) and hawaii-z15 (32 MB). Any other
  .pmtiles extract dropped in that folder is used too (the most detailed archive that covers a tile wins). Made on
  the MacBook with `pmtiles extract https://build.protomaps.com/YYYYMMDD.pmtiles OUT --maxzoom=N [--bbox=...]` (go-pmtiles;
  the US files were fetched on the Chromebook itself with a temporary copy in /tmp, as the Mac's disk was full).
  Speed on the Celeron: a new place complete in 0.3-1.8 s, redraws 0.1-0.2 s, one session at most ~180 MB.
  With the files, the map zooms to 17 (else 14). Credit "© OpenStreetMap contributors" is shown, as required.

| File | Contents |
|------|----------|
| main.py | Entry point; `FakeLocator` and the screenshot test |
| ui.py | `MapScreen`: buttons (Where am I, −, +, World, Close), drag / pinch / double-tap / wheel / keys, cached map picture, the ghost marker, status line, scale bar |
| mapdraw.py | Colours, `View` (Web Mercator view: zoom, pan, to_screen), `Layers` (lazy-loads the npz files), `render()` (sea-depth bands, land, glaciers and ice shelves, built-up areas, lakes, shaded relief, then railways, roads in 3 weights, rivers, state lines, borders, labels; label images cached in `_TEXT`), `_detail_rings` (layers whose features each have their own zoom threshold), `clip_polygon` (keeps zoomed-in drawing fast), `detail(zoom)` level of detail |
| relief.py | `Relief`: shaded relief from relief.npz (4 sizes, chosen by zoom), sampled bilinearly at half resolution, multiplies only land-coloured pixels; `strength(zoom)` |
| location.py | `parse_nmea` (RMC/GGA with checksum), `Locator` (GPS thread scanning serial ports, IP fallback via ipapi.co cached 6 h in ~/.cache/ghost_map/ip.json), `fix()` |
| pmtiles.py | `Archive(path).get(z, x, y)`: reads one tile from a PMTiles v3 file (header, gzip directories, Hilbert tile ids) |
| mvt.py | `decode(data, layers, keys)`: vector-tile protobuf decoder in plain Python + numpy (a layer's geometry in one pass); `Layer` (coords, part starts, holes, props) |
| osm.py | `Tiles`: finds the archives, `lookup()` picks the best decoded tile (or a coarser stand-in while loading), worker thread decodes queued tiles, cache of 40 tiles, `changed` flag |
| osmstyle.py | `STYLES` (fill/line, colour, width by zoom, first zoom; drawing order), kind -> style tables, `prepare()` tags each part with its style and box |
| osmdraw.py | `render()`: tiles on screen (`place_tiles`), each style in order clipped per tile (`TileDraw`), holes via a colour-keyed scratch layer, relief below zoom 11.5 |
| osmlabels.py | Place names (cities to neighbourhoods), road and river names along the line (rotated, with a dark halo), points of interest from zoom 12-16.5 |
| build_data.py | Run on the MacBook: Natural Earth GeoJSON + SR_50M raster -> ~/.local/share/ghost_map/*.npz (40 MB): 3 levels of detail, roads, rail, urban, glaciers, ice shelves, sea depths 200/2000/4000/6000 m (all simplified), places, labels.npz (states, seas, mountain ranges/deserts, peaks, airports by IATA code), relief.npz |

Data: Natural Earth (public domain), 110m / 50m / 10m. Labels, most important first: countries (land_50), seas,
states (before towns when zoomed out), cities (places.npz by rank), mountain ranges and deserts, peaks with heights.
Only labels that fit entirely on screen are drawn. mapdraw.render switches to osmdraw from zoom 8 (OSM_FROM)
when archives exist and returns False while tiles are loading; ui.py draws again when osm.changed (at most about
once a second while more arrive). Redraw: 0.2-0.8 s on the Celeron; up to about 200 MB of memory. Keys: arrows, + / −, Space = where am I, W = world, Esc closes.
