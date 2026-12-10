# Page scanner: navigation map

Hold a printed page (or notes, a whiteboard…) up to the webcam: it is found, straightened, cleaned and read
(tesseract, offline), and saved as Markdown with the page pictures in ~/writing/scans (backed up with the writing).
Run: `scanner` (cage, full screen; runs writing-backup afterwards). `python3 main.py --test /tmp/scan` runs every
step with a fake camera and a made-up page photo, saving into a temporary folder.

| File | Contents |
|------|----------|
| main.py | Entry point (one camera shared by the scanner and portrait screens, switching with their buttons); `FakeCamera`, `test_frame()`, the step-by-step test, `test_portrait()` |
| ui.py | `ScannerScreen`: steps live (outline; Auto captures after 1.3 s still) → review (Keep, Retake, Turn, Colour/Clean, Corners) → corners (drag by hand) → reading → done (text shown, New scan / Close). Close saves kept pages first |
| view.py | Colours, `Fonts`, `button`, `to_surface`/`fit` (OpenCV picture -> pygame), `wrap`, `outline` |
| camera.py | `Camera`: OpenCV V4L2 1280x720 in a thread, `latest()`, `stop()` (camera only open while the app runs) |
| page.py | `find_page` (edges, then bright-shape fallback -> 4 corners), `order`, `straighten` (perspective, up to 2x bigger, edge trimmed), `clean` (divides out uneven light, sharpens), `rotate` |
| ocr.py | `read_text` (tesseract --psm 3, nice), `tidy` (joins lines into paragraphs, mends hyphenation), `real_words`, `read_upright` (sideways pages: both quarter turns tried, the one with more dictionary words wins), `Reader` (background queue) |
| portrait_ui.py | `PortraitScreen` (Funny portraits; `main.py --portrait`, launcher `portraits`, or the Portraits button): live funhouse mirror (Scanner warp shows a small camera inset with the outline it found), 3-2-1 photo, restyle the photo, Look (Sketch / Colour), Strength 1-3, Save to ~/writing/portraits, Pages = back to the scanner |
| funhouse.py | `STYLES`; `scanner_warp` (the scanner's own find_page + straighten, unchanged: George's happy accident, not centred or mirrored); `warp` (Big head, Tiny head, Long face, Swirl, Wobble, Twins: cached remaps around the face); `find_face` (OpenCV Haar cascade, opencv-data); `sketch` (= page.clean) |
| store.py | `Document`: scan-YYYY-MM-DD-HHMM.md, pages as JPEG in scans/images, text under each picture |

Limits (720p camera): a whole A4 page gets ~510 px across, so print under ~12 pt reads poorly; held sideways it
is ~1.75x bigger (tested: 96-99% of words right down to ~10 pt). Handwriting is mostly kept as a picture only.
Packages: python3-opencv, tesseract-ocr (+ -eng, -osd), v4l-utils, opencv-data (face finder).
`python3 main.py --test-portrait /tmp/pt` draws every portrait style on a made-up picture.
