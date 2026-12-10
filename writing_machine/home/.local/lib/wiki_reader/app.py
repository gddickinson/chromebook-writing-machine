"""Offline Wikipedia reader: a full-screen, touch-friendly window over the local kiwix-serve.

Top bar: Back, Forward, Home, Random, a search box (titles suggested as you type in a list under it;
Up/Down and Enter, or tap; other text runs a full-text search), Contents (a panel of sections), Save (keep the article on the home page),
A− / A+ (text size), theme (Dark / Sepia / Light), Close.
Keys: Esc = back (then home, then close) · / or Ctrl+F = search · Ctrl + / − = text size.
Pages outside the local server are blocked (everything here is offline).
Run by ~/.local/bin/wiki-reader inside cage.
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ghost_art"))

from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl
from PyQt6.QtGui import QColor, QKeySequence, QShortcut
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineScript
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
                             QVBoxLayout, QWidget)

import kiwix
import pages
from panels import ListPanel
from store import Store

ZOOMS = [0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.6, 1.8, 2.0]


class OfflinePage(QWebEnginePage):
    """Only the local server: a link to the real internet shows a note instead."""

    def __init__(self, profile, parent, on_blocked):
        super().__init__(profile, parent)
        self.on_blocked = on_blocked

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if url.scheme() in ("data", "about"):
            return True
        if url.toString().startswith(kiwix.BASE):
            better = kiwix.best_url(url.toString()) if is_main_frame else None
            if better:                                  # the illustrated copy (or back to text)
                QTimer.singleShot(0, lambda: self.setUrl(QUrl(better)))
                return False
            return True
        self.on_blocked(url.toString())
        return False


class Reader(QMainWindow):
    def __init__(self, book):
        super().__init__()
        self.book, self.store = book, Store()
        self.suggestions, self.last_open = {}, ("", 0.0)
        self.view = QWebEngineView()
        self.view.setPage(OfflinePage(self.view.page().profile(), self.view, self.blocked))
        self.css_script = QWebEngineScript()
        self.css_script.setName("reading-style")
        self.css_script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        self.css_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        self.early_script = QWebEngineScript()          # theme colours before the page is drawn: no white flash
        self.early_script.setName("early-style")
        self.early_script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        self.early_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        self.build_bar()
        self.message = QLabel("")
        self.message.setObjectName("message")
        self.message.hide()
        root = QWidget()
        lay = QVBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(self.bar); lay.addWidget(self.message); lay.addWidget(self.view, 1)
        self.setCentralWidget(root)
        self.suggest_panel = ListPanel(root, self.choose)
        self.contents_panel = ListPanel(root, self.jump)
        self.search.installEventFilter(self)
        QApplication.instance().focusChanged.connect(self.focus_moved)
        self.view.loadFinished.connect(self.loaded)
        self.view.urlChanged.connect(lambda _: self.update_save())
        for keys, fn in (("Esc", self.escape), ("/", self.slash), ("Ctrl+F", self.focus_search),
                         ("Ctrl+L", self.focus_search), ("Ctrl+=", lambda: self.zoom(+1)),
                         ("Ctrl++", lambda: self.zoom(+1)), ("Ctrl+-", lambda: self.zoom(-1)),
                         ("Alt+Left", self.view.back), ("Alt+Right", self.view.forward)):
            QShortcut(QKeySequence(keys), self, fn, context=Qt.ShortcutContext.ApplicationShortcut)
        self.apply_theme()
        self.view.setZoomFactor(self.store["zoom"])
        self.home()

    # --- top bar ----------------------------------------------------------------------------
    def build_bar(self):
        self.bar = QWidget(); self.bar.setObjectName("bar")
        h = QHBoxLayout(self.bar)
        h.setContentsMargins(10, 8, 10, 8); h.setSpacing(8)

        def btn(label, fn, width=None):
            b = QPushButton(label); b.clicked.connect(fn); b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            if width:
                b.setFixedWidth(width)
            h.addWidget(b)
            return b
        btn("Back", self.view.back, 90); btn("Forward", self.view.forward, 110)
        btn("Home", self.home, 90); btn("Random", lambda: self.open(kiwix.random_url(self.book)), 110)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search Wikipedia…")
        self.search.setClearButtonEnabled(True)
        h.addWidget(self.search, 1)
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(120)
        self.timer.timeout.connect(self.fetch_suggestions)
        self.search.textEdited.connect(self.edited)
        self.search.returnPressed.connect(self.enter)
        self.contents_btn = btn("Contents", self.contents, 120)
        self.save_btn = btn("Save", self.toggle_save, 100)
        btn("A−", lambda: self.zoom(-1), 60); btn("A+", lambda: self.zoom(+1), 60)
        self.theme_btn = btn("", self.next_theme, 100)
        btn("Close", self.close, 90)

    def style(self):
        t = pages.THEMES[self.store["theme"]]
        return f"""
QWidget#bar {{ background: {t['ui_bg']}; }}
QPushButton {{ background: {t['ui_button']}; color: {t['ui_fg']}; border: none; border-radius: 10px;
  font: 18px "Inter"; min-height: 46px; padding: 0 10px; }}
QPushButton:pressed {{ background: {t['accent']}; color: {t['bg']}; }}
QPushButton#saved {{ background: {t['accent']}; color: {t['bg']}; }}
QLineEdit {{ background: {t['bg']}; color: {t['fg']}; border: 2px solid {t['ui_button']}; border-radius: 10px;
  font: 20px "Inter"; min-height: 42px; padding: 0 12px; }}
QLineEdit:focus {{ border-color: {t['accent']}; }}
QLabel#message {{ background: {t['panel']}; color: {t['fg']}; font: 17px "Inter"; padding: 8px 16px; }}
QListWidget#panel {{ background: {t['panel']}; color: {t['fg']}; font: 20px "Inter"; border: 2px solid {t['border']};
  border-radius: 10px; padding: 4px; }}
QListWidget#panel::item {{ padding: 0 12px; border-radius: 8px; }}
QListWidget#panel::item:selected, QListWidget#panel::item:hover {{ background: {t['accent']}; color: {t['bg']}; }}
"""

    # --- navigation ---------------------------------------------------------------------------
    def open(self, url):
        last, when = self.last_open
        if url == last and time.time() - when < 1.0:     # Enter + completer can both fire
            return
        self.last_open = (url, time.time())
        self.suggest_panel.hide(); self.contents_panel.hide()
        self.view.setUrl(QUrl(url))
        self.view.setFocus()

    def home(self):
        a = lambda p: kiwix.article_url(self.book, p)
        html = pages.home_html(self.store["theme"], self.book, self.store["saved"], self.store["recent"], a,
                               kiwix.random_url(self.book), kiwix.main_page_url(self.book))
        self.view.setHtml(html, QUrl(kiwix.BASE + "/"))

    def at_home(self):
        return self.view.url().toString().rstrip("/") == kiwix.BASE

    def escape(self):
        if self.contents_panel.isVisible() or self.suggest_panel.isVisible():
            self.contents_panel.hide(); self.suggest_panel.hide()
        elif self.search.hasFocus():
            self.search.clear() if self.search.text() else None
            self.view.setFocus()
        elif self.view.history().canGoBack():
            self.view.back()
        elif not self.at_home():
            self.home()
        else:
            self.close()

    def slash(self):
        self.search.insert("/") if self.search.hasFocus() else self.focus_search()

    def focus_search(self):
        self.search.setFocus(); self.search.selectAll()

    def blocked(self, url):
        self.say("That link goes to the internet; this reader is offline.")

    def say(self, text, ms=4000):
        self.message.setText(text); self.message.show()
        QTimer.singleShot(ms, self.message.hide)

    # --- search ---------------------------------------------------------------------------------
    def edited(self, text):
        if text.startswith("/"):              # "/" means "go to search": don't keep it if the box had focus
            self.search.setText(text.lstrip("/"))
        self.timer.start()

    def fetch_suggestions(self):
        text = self.search.text().strip()
        if len(text) < 2 or not self.search.hasFocus():
            self.suggest_panel.hide()
            return
        found = kiwix.suggest(self.book, text, count=9)
        self.suggestions = {t: p for t, p in found}
        entries = [(t, ("article", p), 0) for t, p in found] + [(f"Search all articles for “{text}”", ("search", text), 0)]
        g = self.search.geometry()
        top = self.bar.geometry().bottom() + 4
        self.suggest_panel.show_items(entries, g.x() - 60, top, max(g.width() + 120, 560), self.height() - top - 20)

    def choose(self, data):
        kind, value = data
        self.open(kiwix.article_url(self.book, value) if kind == "article" else kiwix.search_url(self.book, value))
        QTimer.singleShot(0, self.search.clear)

    def enter(self):
        picked = self.suggest_panel.current() if self.suggest_panel.isVisible() else None
        if picked:
            return self.choose(picked)
        text = self.search.text().strip()
        if not text:
            return
        exact = next((p for t, p in self.suggestions.items() if t.lower() == text.lower()), None)
        self.choose(("article", exact) if exact else ("search", text))

    def eventFilter(self, obj, event):
        """Up / Down in the search box move through the suggestions."""
        if obj is self.search and event.type() == QEvent.Type.KeyPress and self.suggest_panel.isVisible():
            if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                self.suggest_panel.move_selection(1 if event.key() == Qt.Key.Key_Down else -1)
                return True
        return super().eventFilter(obj, event)

    def focus_moved(self, old, new):
        if new is not self.search:
            self.suggest_panel.hide()

    # --- page features --------------------------------------------------------------------------
    def loaded(self, ok):
        path = kiwix.path_of(self.view.url().toString())
        if ok and path:
            self.store.visited(path, self.view.title() or path.replace("_", " "))
        self.update_save()

    def update_save(self):
        path = kiwix.path_of(self.view.url().toString())
        saved = bool(path) and self.store.is_saved(path)
        self.save_btn.setText("Saved" if saved else "Save")
        self.save_btn.setObjectName("saved" if saved else "")
        self.save_btn.style().unpolish(self.save_btn); self.save_btn.style().polish(self.save_btn)
        self.save_btn.setEnabled(bool(path)); self.contents_btn.setEnabled(bool(path))

    def toggle_save(self):
        path = kiwix.path_of(self.view.url().toString())
        if path:
            now = self.store.toggle_saved(path, self.view.title() or path)
            self.say("Saved: it is on the home page." if now else "Removed from saved articles.", 2500)
            self.update_save()

    def contents(self):
        if self.contents_panel.isVisible():
            self.contents_panel.hide()
            return

        def show(headings):
            if not headings:
                self.say("This page has no sections.", 2500)
                return
            entries = [("Top of the page", None, 0)] + [(text, hid, 1 if tag == "H3" else 0)
                                                        for tag, hid, text in headings]
            top = self.bar.geometry().bottom() + 4
            width = 460
            self.contents_panel.show_items(entries, self.width() - width - 12, top, width, self.height() - top - 16)
        self.view.page().runJavaScript(pages.HEADINGS_JS, show)

    def jump(self, hid):
        self.contents_panel.hide()
        js = "window.scrollTo(0, 0)" if hid is None else pages.SCROLL_TO_JS % repr(hid)
        self.view.page().runJavaScript(js)
        self.view.setFocus()

    def zoom(self, step):
        cur = self.view.zoomFactor()
        i = min(range(len(ZOOMS)), key=lambda k: abs(ZOOMS[k] - cur))
        z = ZOOMS[max(0, min(len(ZOOMS) - 1, i + step))]
        self.view.setZoomFactor(z)
        self.store["zoom"] = z
        self.say(f"Text size {int(z * 100)}%", 1500)

    def next_theme(self):
        order = pages.THEME_ORDER
        self.store["theme"] = order[(order.index(self.store["theme"]) + 1) % len(order)]
        self.apply_theme()
        if self.at_home():
            self.home()

    def apply_theme(self):
        theme = self.store["theme"]
        js = "if (!document.getElementById('wr-home')) { document.adoptedStyleSheets = [];" + pages.APPLY_CSS_JS % repr(pages.reading_css(theme)) + "}"
        scripts = self.view.page().scripts()
        for name in ("reading-style", "early-style"):
            for old in scripts.find(name):
                scripts.remove(old)
        self.early_script.setSourceCode(pages.EARLY_CSS_JS % (repr(pages.reading_css(theme)), repr(kiwix.BASE)))
        scripts.insert(self.early_script)
        self.css_script.setSourceCode(js)
        scripts.insert(self.css_script)
        self.view.page().runJavaScript(js)
        self.view.page().setBackgroundColor(QColor(pages.THEMES[theme]["bg"]))
        self.theme_btn.setText(theme)
        self.setStyleSheet(self.style())


def main():
    book = kiwix.book()
    app = QApplication(sys.argv)
    app.setApplicationName("Offline Wikipedia")
    if not book:
        print("No Wikipedia file in", kiwix.LIBRARY, file=sys.stderr)
        return 1
    w = Reader(book)
    if "--screenshot" in sys.argv:            # test: draw home, an article and a search, save PNGs, quit
        from shots import screenshots
        screenshots(app, w, sys.argv[sys.argv.index("--screenshot") + 1])
    w.showFullScreen()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
