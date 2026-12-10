# Offline Wikipedia reader: navigation map

A full-screen PyQt6 WebEngine window over the local kiwix-serve (port 8090; the ZIM file is on the memory card).
Run with `wiki-reader` (starts kiwix-serve if needed, then runs it in cage). Menu: Read → Offline Wikipedia.
Test without a screen: `cage` headless + `app.py --screenshot /tmp/wr` (see shots.py).

| File | Contents |
|------|----------|
| app.py | `Reader` window: top bar (Back, Forward, Home, Random, search, Contents, Save, A−/A+, theme, Close), keys, navigation, `OfflinePage` (blocks internet links) |
| panels.py | `ListPanel`: in-window lists for the title suggestions and the Contents panel (cage misplaces pop-up windows) |
| pages.py | `THEMES` (Dark/Sepia/Light), `reading_css()` laid over every page (as `EARLY_CSS_JS` before the first paint, then a `<style>` when the page is ready), JS helpers (apply style, headings, scroll), `home_html()` |
| kiwix.py | Server address, `book()`, `suggest()`, article/search/random/main-page URLs, `path_of()` |
| store.py | `Store`: recent and saved articles, theme and text size (~/.local/share/wiki_reader/state.json) |
| shots.py | Off-screen screenshot test (uses grim) |

Flow: app → kiwix (URLs, suggestions), pages (look), panels (lists), store (history and settings).
