# Ghost sky: navigation map

"Sky tonight": the whole sky above you as a circle (zenith in the middle, horizon round the edge), with the stars,
constellations, Milky Way, planets, the Moon (with its phase) and the Sun, for your place and time. Offline.
Run: `sky` (cage, full screen). `python3 main.py --screenshot /tmp/sky` draws five test screens.
Place: GPS or internet estimate via ../ghost_map/location.py (`Locator`); the last one is kept for the daily card.

| File | Contents |
|------|----------|
| main.py | Entry point; `FakeLocator` and the screenshot test (Chicago evening, day, dusk; London with the Moon; Sydney) |
| ui.py | `SkyScreen`: buttons (−1 h, Now, +1 h, Tonight, Turn, Lines, Close), tap to name, drag round to turn, keys; right panel (time, place, Sun, darkness, Moon phase and rise/set, planets, tapped object) |
| chart.py | `SkyChart.render()`: sky colour from the Sun's height, Milky Way, constellation lines and names, stars (size by brightness, colour by B-V; fainter stars hidden in twilight), Sun, Moon (`draw_moon`), planets; labels placed without overlaps; `hits` for taps, `nearest()`, `describe()` |
| astro.py | Paul Schlyter's method: `planet()`, `sun()`, `moon()` (topocentric), `moon_phase()`, `lst()`, `altaz()`, `refract()`, `precess()` (J2000 stars to today) |
| events.py | `position()`, `bodies()`, `rise_set()`, `night()` (Sun 12° down), `planets_tonight()`, `tonight()` (plain-English lines, used by `ghost-today`), `direction()`, `height()` |
| place.py | `remember(fix)` / `last_place()`: ~/.cache/ghost_sky/place.json, else the map's internet estimate, else Chicago |
| build_data.py | Run on the MacBook: d3-celestial JSON -> ~/.local/share/ghost_sky/sky.npz (5044 stars to magnitude 6, 59 names, 743 constellation lines, 89 constellation names, Milky Way in 5 levels) |

Accuracy, checked against Skyfield with JPL DE421 (2026-12-09): Sun and planets within 1.6′, Moon within 4.1′,
rise and set times within 2 minutes. Data: d3-celestial by Olaf Frohn (BSD licence, LICENSE-d3-celestial.txt in the data folder).
Redraw 0.2-0.4 s on the Celeron; the chart redraws every 30 s while showing "now".
