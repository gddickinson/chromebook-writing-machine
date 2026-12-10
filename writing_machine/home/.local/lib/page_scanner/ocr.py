"""Reading the text on a page with tesseract (offline), in a background thread.
`read_text(img)` -> Markdown-ish text: lines of a paragraph joined, hyphenated words mended, blank lines kept."""
import os
import re
import subprocess
import tempfile
import threading

import cv2


def tidy(raw):
    paras, cur = [], []
    for line in raw.replace("\f", "").splitlines():
        line = line.strip()
        if not line:
            if cur:
                paras.append(cur); cur = []
            continue
        cur.append(line)
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        text = p[0]
        for line in p[1:]:
            if re.search(r"[A-Za-z]-$", text) and line[:1].islower():
                text = text[:-1] + line
            else:
                text += " " + line
        if len(text) > 1 or text.isalnum():
            out.append(text)
    return "\n\n".join(out)


def read_text(img, lang="eng"):
    fd, path = tempfile.mkstemp(suffix=".png", prefix="scan-")
    os.close(fd)
    try:
        cv2.imwrite(path, img)
        r = subprocess.run(["nice", "tesseract", path, "-", "-l", lang, "--psm", "3"],
                           capture_output=True, text=True, timeout=180)
        return tidy(r.stdout)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    finally:
        os.unlink(path)


_WORDS = None


def real_words(text):
    """How many words of 3+ letters are in the system word list: a measure of how well a page was read."""
    global _WORDS
    if _WORDS is None:
        try:
            _WORDS = {w.strip().lower() for w in open("/usr/share/dict/words", encoding="utf-8", errors="ignore")}
        except OSError:
            _WORDS = set()
    return sum(1 for w in re.findall(r"[A-Za-z]{3,}", text) if w.lower() in _WORDS)


def read_upright(img):
    """A page held sideways comes out on its side: try both quarter turns and keep the one that reads better.
    Returns (quarter turns clockwise, text)."""
    h, w = img.shape[:2]
    if h >= 0.9 * w:
        return 0, read_text(img)
    best = (-1, 0, "")
    for q in (1, 3):
        text = read_text(cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE if q == 1 else cv2.ROTATE_90_COUNTERCLOCKWISE))
        score = real_words(text)
        if score > best[0]:
            best = (score, q, text)
    return best[1], best[2]


class Reader:
    """Reads pages one after another in the background: add(page_number, img);
    results[page_number] = (quarter turns to make it upright, text)."""
    def __init__(self):
        self.results, self.queue = {}, []
        self.lock = threading.Lock()
        self.busy = False

    def add(self, n, img):
        with self.lock:
            self.queue.append((n, img))
            if not self.busy:
                self.busy = True
                threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            with self.lock:
                if not self.queue:
                    self.busy = False
                    return
                n, img = self.queue.pop(0)
            result = read_upright(img)
            with self.lock:
                self.results[n] = result

    def pending(self):
        with self.lock:
            return len(self.queue) + int(self.busy)
