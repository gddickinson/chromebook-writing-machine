"""Saving a scan: one Markdown file per session in ~/writing/scans (backed up with the rest of the writing),
each page's picture in ~/writing/scans/images, linked above the page's text."""
import datetime as dt
import os

import cv2

SCANS = os.path.expanduser("~/writing/scans")


class Document:
    def __init__(self, root=SCANS):
        self.root = root
        self.started = dt.datetime.now()
        self.name = self.started.strftime("scan-%Y-%m-%d-%H%M")
        self.pages = []                            # dicts: image (what is saved), ocr (cleaned greyscale), turns
        n = 2
        while os.path.exists(self.path()):         # two scans in the same minute
            self.name = self.started.strftime("scan-%Y-%m-%d-%H%M") + f"-{n}"; n += 1

    def path(self):
        return os.path.join(self.root, self.name + ".md")

    def add(self, image, for_reading, turns=0):
        self.pages.append({"image": image, "ocr": for_reading, "turns": turns})
        return len(self.pages)

    def save(self, texts):
        """texts: {page number: (extra quarter turns found by the reader, text)}. Returns the Markdown path."""
        os.makedirs(os.path.join(self.root, "images"), exist_ok=True)
        when = self.started.strftime("%A %-d %B %Y, %H:%M")
        out = [f"# Scan, {when}", ""]
        for n, p in enumerate(self.pages, 1):
            turns, text = texts.get(n, (0, ""))
            img = p["image"]
            for _ in range(turns % 4):
                img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
            rel = f"images/{self.name}-p{n}.jpg"
            cv2.imwrite(os.path.join(self.root, rel), img, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if len(self.pages) > 1:
                out += [f"## Page {n}", ""]
            out += [f"![Page {n}]({rel})", ""]
            out += [text.strip() if text.strip() else "*(No text could be read from this page; its picture is above.)*", ""]
        tmp = self.path() + ".tmp"
        with open(tmp, "w") as f:
            f.write("\n".join(out))
        os.replace(tmp, self.path())
        return self.path()
