"""Talking to the local kiwix-serve (offline Wikipedia on the memory card).

BASE is the server. Two books can be on the card: book() is the complete text-only Wikipedia (used for
search and suggestions); picture_book() is the illustrated "top articles" edition, if present.
best_url(url) sends an article to the illustrated copy when it has it, and back to the text book when not; suggest(term) gives title suggestions as you type;
article_url / search_url / random_url build addresses; path_of(url) turns an article address back
into its path (for history and bookmarks).
"""
import glob, json, os, urllib.parse, urllib.request

BASE = "http://127.0.0.1:8090"
LIBRARY = "/media/library/wikipedia"


def books():
    return [os.path.basename(z)[:-4] for z in sorted(glob.glob(os.path.join(LIBRARY, "*.zim")))]


def book():
    names = books()
    return next((n for n in names if "_all_" in n), names[-1] if names else None)


def picture_book():
    main = book()
    return next((n for n in books() if "maxi" in n and n != main), None)


def exists(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=0.8) as r:
            return r.status == 200
    except OSError:
        return False


def best_url(url):
    """The illustrated copy of an article if there is one; the text copy for links the illustrated book lacks.
    Returns None when the url should be left alone."""
    main, pics = book(), picture_book()
    if not pics:
        return None
    path = path_of(url, main)
    if path:
        better = article_url(pics, path) + ("#" + url.split("#", 1)[1] if "#" in url else "")
        return better if exists(article_url(pics, path)) else None
    path = path_of(url, pics)
    if path and not exists(article_url(pics, path)):
        return article_url(main, path)
    return None


def suggest(book_name, term, count=12):
    """[(title, path)] for titles starting with / containing term."""
    q = urllib.parse.urlencode({"content": book_name, "term": term, "count": count})
    try:
        with urllib.request.urlopen(f"{BASE}/suggest?{q}", timeout=0.6) as r:
            items = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return []
    return [(i["value"], i["path"]) for i in items if i.get("kind") == "path" and i.get("path")]


def article_url(book_name, path):
    return f"{BASE}/content/{book_name}/{urllib.parse.quote(path)}"


def search_url(book_name, text):
    return f"{BASE}/search?" + urllib.parse.urlencode({"content": book_name, "pattern": text, "pageLength": 40})


def random_url(book_name):
    return f"{BASE}/random?content={book_name}"


def main_page_url(book_name):
    return f"{BASE}/content/{book_name}/"


def path_of(url, book_name=None):
    """'Calcium_signaling' for an article address (in book_name, or in any book if None), else None."""
    names = [book_name] if book_name else books()
    prefix = next((f"{BASE}/content/{n}/" for n in names if url.startswith(f"{BASE}/content/{n}/")), None)
    if not prefix:
        return None
    path = urllib.parse.unquote(url[len(prefix):].split("#")[0])
    return path or None
