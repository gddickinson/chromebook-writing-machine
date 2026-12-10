"""Funny portraits: funhouse-mirror distortions of a camera picture, centred on your face.

"Scanner warp" is the scanner's happy accident, kept exactly as the scanner does it: the outline of your head and
shoulders is taken for a page and "straightened" (page.find_page + page.straighten; Sketch = page.clean). It is not
centred on anything and is not mirrored. The others are remaps around the face: Big head, Tiny head, Long face, Swirl,
Wobble, Twins.
warp(img, style, centre, radius, strength, phase) works at any size; sketch() is the scanner's pencil look.
"""
import cv2
import numpy as np

import page

STYLES = ["Scanner warp", "Big head", "Tiny head", "Long face", "Swirl", "Wobble", "Twins"]
CASCADE = "/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml"
_detector = None
_maps = {}


def find_face(img):
    """(cx, cy, size) of the biggest face, or None. img: BGR, any size (searched at 320 px wide)."""
    global _detector
    if _detector is None:
        _detector = cv2.CascadeClassifier(CASCADE)
        if _detector.empty():
            _detector = False
    if _detector is False:
        return None
    k = 320 / img.shape[1]
    gray = cv2.equalizeHist(cv2.cvtColor(cv2.resize(img, None, fx=k, fy=k), cv2.COLOR_BGR2GRAY))
    faces = _detector.detectMultiScale(gray, 1.15, 4, minSize=(36, 36))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return (x + w / 2) / k, (y + h / 2) / k, max(w, h) / k


def _grid(w, h):
    return np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))


def _remap_maps(style, w, h, cx, cy, R, s):
    """Where each output pixel takes its colour from (dst -> src), cached by rounded parameters."""
    key = (style, w, h, int(cx) // 6, int(cy) // 6, int(R) // 6, s)
    if key in _maps:
        return _maps[key]
    x, y = _grid(w, h)
    dx, dy = x - cx, y - cy
    d = np.sqrt(dx * dx + dy * dy) / R
    inside = d < 1
    sx, sy = x.copy(), y.copy()
    if style in ("Big head", "Tiny head"):
        k = (0.22 * s) if style == "Big head" else (-0.16 * s)
        f = np.where(inside, np.power(np.maximum(d, 1e-3), k), 1.0)
        sx, sy = cx + dx * f, cy + dy * f
    elif style == "Long face":
        g = 1 - 0.18 * s * np.exp(-(dx / R) ** 2)              # squeeze the sampling near the face: it grows tall
        sy = cy + dy * g
    elif style == "Swirl":
        a = np.where(inside, 1.1 * s * (1 - d) ** 2, 0)
        ca, sa = np.cos(a), np.sin(a)
        sx, sy = cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
    elif style == "Twins":
        sx = np.where(x < cx, x, 2 * cx - x)
    maps = cv2.convertMaps(sx.astype(np.float32), sy.astype(np.float32), cv2.CV_16SC2)
    if len(_maps) > 24:
        _maps.clear()
    _maps[key] = maps
    return maps


def warp(img, style, centre, radius, strength=2, phase=0.0):
    h, w = img.shape[:2]
    cx, cy = centre
    if style == "Wobble":                                       # a rippling funhouse mirror (moves with phase)
        x, y = _grid(w, h)
        amp = 0.012 * w * strength
        sx = x + amp * np.sin(y / (0.06 * h) + phase)
        sy = y + 0.5 * amp * np.sin(x / (0.09 * w) + phase * 0.7)
        return cv2.remap(img, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m1, m2 = _remap_maps(style, w, h, cx, cy, max(20.0, radius * 1.7), strength)
    return cv2.remap(img, m1, m2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def scanner_warp(img, max_side=2200, corners=None):
    """The page scanner's own steps on a picture with no page in it: whatever four-cornered outline it finds
    (often head and shoulders) is stretched to a rectangle. Returns (picture or None, corners or None)."""
    corners = page.find_page(img) if corners is None else corners
    return (None, None) if corners is None else (page.straighten(img, corners, max_side), corners)


def sketch(img):
    """The scanner's clean-up as a pencil look (greyscale, back as BGR)."""
    return cv2.cvtColor(page.clean(img), cv2.COLOR_GRAY2BGR)
