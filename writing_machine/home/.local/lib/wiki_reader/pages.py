"""What the reader looks like: colour themes, the reading style laid over every Wikipedia page,
small JavaScript helpers, and the home page (search hint, saved and recent articles).
"""
import html

from art import ghost_svg

THEMES = {
    "Dark":  dict(bg="#16181d", fg="#d8dae0", head="#f2f3f6", link="#7fb4ef", panel="#1f2229", border="#343945",
                  dim="#8a90a0", ui_bg="#1c1f26", ui_button="#2a2e38", ui_fg="#dcdfe6", accent="#61afef"),
    "Sepia": dict(bg="#f4ecd8", fg="#3b3226", head="#2a2218", link="#8a4b16", panel="#ebe0c6", border="#d3c4a0",
                  dim="#7c6d55", ui_bg="#e6dabe", ui_button="#d9caa6", ui_fg="#3b3226", accent="#a0611f"),
    "Light": dict(bg="#ffffff", fg="#202122", head="#000000", link="#3366cc", panel="#f6f7f9", border="#dadde3",
                  dim="#6b7280", ui_bg="#eef0f3", ui_button="#dde1e7", ui_fg="#202122", accent="#3366cc"),
}
THEME_ORDER = list(THEMES)


def reading_css(theme):
    t = THEMES[theme]
    return f"""
html, body, .mw-page-container, .mw-body, .vector-body, main {{ background: {t['bg']} !important; color: {t['fg']} !important; }}
.mw-page-container {{ max-width: 60em !important; margin: 0 auto !important; padding: 0 1.4em 4em !important; }}
body {{ font-family: "Bitstream Charter", "DejaVu Serif", serif !important; }}
.mw-body, .vector-body, #bodyContent, .mw-parser-output {{ font-size: 20px !important; line-height: 1.65 !important; }}
h1, h2, h3, h4, .firstHeading {{ color: {t['head']} !important; font-family: "Inter", "DejaVu Sans", sans-serif !important;
  border-color: {t['border']} !important; line-height: 1.3 !important; }}
h1, .firstHeading {{ font-size: 2.1em !important; margin-top: 0.6em !important; }}
a, a:visited {{ color: {t['link']} !important; text-decoration: none !important; }}
a:hover {{ text-decoration: underline !important; }}
table, th, td, .infobox, .wikitable, .navbox, .sidebar, .thumbinner, .hatnote, .ambox, .reflist, pre, code {{
  background: {t['panel']} !important; color: {t['fg']} !important; border-color: {t['border']} !important; }}
.infobox {{ font-size: 0.78em !important; max-width: 24em !important; width: auto !important; margin-left: 1.5em !important; }}
.mw-editsection, .noprint, .mw-jump-link, .vector-header-container, .vector-page-toolbar, .mw-footer, #footer,
.vector-column-start, .vector-column-end, .navbox, .catlinks, .mw-indicators {{ display: none !important; }}
sup.reference {{ font-size: 0.7em !important; }}
img {{ max-width: 100% !important; height: auto !important; border-radius: 4px; }}
img {{ filter: {"brightness(0.88)" if theme == "Dark" else "none"} !important; }}
figure, .thumb, .mw-default-size {{ max-width: 100% !important; }}
figcaption, .thumbcaption {{ font-size: 0.82em !important; color: {t['dim']} !important; line-height: 1.4 !important; }}
::selection {{ background: {t['accent']}; color: {t['bg']}; }}
/* kiwix search results */
body:has(.results) {{ max-width: 54em !important; margin: 0 auto !important; padding: 1.4em 1.6em 3em !important;
  font-family: "Inter", "DejaVu Sans", sans-serif !important; font-size: 19px !important; }}
.header {{ color: {t['dim']} !important; font-size: 1.05em !important; margin-bottom: 1.2em !important; }}
.footer {{ color: {t['dim']} !important; margin-top: 1.5em !important; font-size: 1.05em !important; }}
.footer a {{ display: inline-block !important; padding: 0.3em 0.7em !important; }}
.results ul {{ padding-left: 0 !important; }}
.results li {{ list-style: none !important; margin: 0 0 1.4em !important; padding: 0.8em 1em !important;
  background: {t['panel']} !important; border-radius: 12px !important; }}
.results a {{ font-size: 1.2em !important; font-weight: 600 !important; }}
.results cite {{ display: block !important; color: {t['fg']} !important; opacity: 0.85; font-style: normal !important;
  line-height: 1.5 !important; margin: 0.3em 0 !important; font-size: 0.92em !important; }}
.results .book-title {{ display: none !important; }}
.results .informations {{ color: {t['dim']} !important; font-size: 0.85em !important; }}
"""


# Run on every page: put the reading style in (or replace it).
APPLY_CSS_JS = """
(function(css) {
  var s = document.getElementById('wr-style');
  if (!s) { s = document.createElement('style'); s.id = 'wr-style'; (document.head || document.documentElement).appendChild(s); }
  s.textContent = css;
})(%s);
"""

HEADINGS_JS = """
Array.from(document.querySelectorAll('h2[id], h3[id], h2 > span[id], h3 > span[id]')).map(function (h) {
  var el = h.tagName === 'SPAN' ? h.parentElement : h;
  return [el.tagName, h.id, el.textContent.trim()];
}).filter(function (x) { return !/^(References|External links|Notes|Further reading|See also|Sources|Bibliography)$/.test(x[2]); })
"""

# Run when each page is created, before anything is drawn: the document has no elements yet, so a <style>
# cannot be added; a constructed stylesheet can (adoptedStyleSheets). Only on kiwix pages, not the home page.
EARLY_CSS_JS = """
(function(css, base) {
  if (location.href.indexOf(base) !== 0) return;
  var sheet = new CSSStyleSheet(); sheet.replaceSync(css);
  document.adoptedStyleSheets = [sheet];
})(%s, %s);
"""

SCROLL_TO_JS = "var e = document.getElementById(%s); if (e) e.scrollIntoView({behavior: 'smooth', block: 'start'});"


def home_html(theme, book_name, saved, recent, article_url, random_url, main_url):
    t = THEMES[theme]
    esc = html.escape

    def items(entries, limit):
        if not entries:
            return '<p class="none">Nothing yet.</p>'
        return "<ul>" + "".join(f'<li><a href="{esc(article_url(e["path"]))}">{esc(e["title"])}</a></li>'
                                for e in entries[:limit]) + "</ul>"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Offline Wikipedia</title><style>
body {{ background: {t['bg']}; color: {t['fg']}; font-family: "Inter", "DejaVu Sans", sans-serif; margin: 0; }}
.wrap {{ max-width: 60em; margin: 0 auto; padding: 2.2em 2em; }}
h1 {{ font-size: 2.4em; font-weight: 700; margin: 0 0 0.2em; color: {t['head']}; }}
.sub {{ color: {t['dim']}; font-size: 1.15em; margin-bottom: 2em; }}
.big {{ display: inline-block; background: {t['panel']}; border: 1px solid {t['border']}; border-radius: 14px;
  padding: 0.9em 1.4em; margin: 0 0.8em 0.8em 0; font-size: 1.2em; color: {t['link']}; text-decoration: none; }}
.cols {{ display: flex; gap: 3em; margin-top: 1.6em; }} .col {{ flex: 1; }}
h2 {{ font-size: 1.3em; color: {t['head']}; border-bottom: 1px solid {t['border']}; padding-bottom: 0.3em; }}
ul {{ list-style: none; padding: 0; margin: 0; }} li {{ margin: 0 0 0.7em; font-size: 1.15em; }}
a {{ color: {t['link']}; text-decoration: none; }} .none {{ color: {t['dim']}; }}
.top {{ display: flex; align-items: center; gap: 1.4em; }}
.ghost {{ animation: float 4s ease-in-out infinite; flex: none; }}
@keyframes float {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-8px); }} }}
.tip {{ color: {t['dim']}; margin-top: 2.5em; font-size: 1em; line-height: 1.6; }}
</style></head><body><div class="wrap" id="wr-home">
<div class="top"><div class="ghost">{ghost_svg(110, "happy")}</div><div>
<h1>Offline Wikipedia</h1>
<div class="sub">All of English Wikipedia (text), on the memory card. Type in the search box at the top:
titles appear as you type.</div></div></div>
<a class="big" href="{esc(main_url)}">Wikipedia's front page</a><a class="big" href="{esc(random_url)}">A random article</a>
<div class="cols"><div class="col"><h2>Saved</h2>{items(saved, 20)}</div>
<div class="col"><h2>Recently read</h2>{items(recent, 20)}</div></div>
<div class="tip">Tap a link to follow it. <b>Contents</b> jumps to a section, <b>Save</b> keeps an article here,
<b>A−</b>/<b>A+</b> change the text size, the theme button changes the colours.<br>
Keys: Esc = back · / = search · Ctrl + / − = text size · Search key = writing menu.</div>
</div></body></html>"""
