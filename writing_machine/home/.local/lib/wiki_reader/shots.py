"""Off-screen test for the reader: runs a few steps on timers and screenshots each with grim
(the reader must run inside cage). python3 app.py --screenshot /tmp/wr  ->  /tmp/wr-home.png, ..."""
import subprocess

from PyQt6.QtCore import QTimer

import kiwix


def screenshots(app, w, prefix):
    def shot(name):
        subprocess.run(["grim", "-s", "0.6", f"{prefix}-{name}.png"])
        print("shot", name, flush=True)

    def search(text):
        w.search.setFocus(); w.search.setText(text); w.fetch_suggestions()
    steps = [
        (4000, lambda: shot("home")),
        (100, lambda: w.open(kiwix.article_url(w.book, "PIEZO1"))),
        (4500, lambda: shot("article")),
        (100, lambda: search("calcium sig")),
        (1500, lambda: shot("suggest")),
        (100, lambda: (w.search.setText("mechanosensitive channel"), w.suggest_panel.hide(), w.enter())),
        (4000, lambda: shot("results")),
        (100, lambda: w.open(kiwix.article_url(w.book, "Calcium_signaling"))),
        (3500, w.contents),
        (1200, lambda: shot("contents")),
        (100, lambda: (w.jump("Calcium_Concentration_Regulation"), w.next_theme())),
        (1200, lambda: shot("sepia")),
        (100, lambda: (w.next_theme(), w.next_theme(), w.toggle_save(), w.home())),
        (2500, lambda: shot("home2")),
        (100, lambda: w.open(kiwix.article_url(w.book, "Moon"))),        # -> the illustrated copy
        (5000, lambda: shot("pictures")),
        (100, lambda: w.open(kiwix.article_url(kiwix.picture_book() or w.book, "Kecksburg_UFO_incident"))),
        (4000, lambda: (shot("fallback"), print("fallback url:", w.view.url().toString(), flush=True))),
        (100, app.quit),
    ]
    delay = 0
    for wait, fn in steps:
        delay += wait
        QTimer.singleShot(delay, fn)
