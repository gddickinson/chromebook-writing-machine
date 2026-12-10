"""Finding the page in a camera picture, straightening it, and cleaning it up for reading.

find_page(frame) -> 4 corners (top-left, top-right, bottom-right, bottom-left; float32 Nx2) or None
straighten(frame, corners) -> the page as a flat rectangle, enlarged so letters are big enough to read
clean(img) -> greyscale with an even white background (shadows and uneven light divided out), crisp text
"""
import cv2
import numpy as np


def order(pts):
    pts = np.asarray(pts, np.float32).reshape(4, 2)
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.float32([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]])


def _quad_ok(q, area_min):
    q = q.reshape(4, 2).astype(np.float32)
    return cv2.isContourConvex(q.astype(np.int32)) and cv2.contourArea(q) > area_min


def find_page(frame):
    h, w = frame.shape[:2]
    k = 640 / w
    small = cv2.resize(frame, (640, int(h * k)), interpolation=cv2.INTER_AREA)
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    area_min = 0.10 * small.shape[0] * small.shape[1]
    edges = cv2.dilate(cv2.Canny(gray, 40, 120), np.ones((3, 3), np.uint8))
    for source in (edges, None):
        if source is None:                       # second try: the page is the big bright shape
            _, source = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            source = cv2.morphologyEx(source, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        contours, _ = cv2.findContours(source, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(contours, key=cv2.contourArea, reverse=True)[:8]:
            if cv2.contourArea(c) < area_min:
                break
            hull = cv2.convexHull(c)
            peri = cv2.arcLength(hull, True)
            for eps in (0.02, 0.03, 0.05):
                q = cv2.approxPolyDP(hull, eps * peri, True)
                if len(q) == 4 and _quad_ok(q, area_min):
                    return order(q / k)
    return None


def straighten(frame, corners, max_side=2200):
    tl, tr, br, bl = corners
    wid = max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))
    hei = max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))
    scale = min(2.0, max_side / max(wid, hei))           # enlarge up to 2x: easier for the text reader
    W, H = int(wid * scale), int(hei * scale)
    M = cv2.getPerspectiveTransform(np.float32(corners), np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]]))
    flat = cv2.warpPerspective(frame, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    m = max(2, int(0.01 * min(W, H)))                     # trim the page's own edge (it reads as a dotted line)
    return flat[m:H - m, m:W - m]


def clean(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    h, w = gray.shape
    k = 400 / max(h, w)
    small = cv2.resize(gray, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
    bg = cv2.morphologyEx(small, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))   # paper brightness, without the ink
    bg = cv2.resize(cv2.GaussianBlur(bg, (21, 21), 0), (w, h), interpolation=cv2.INTER_CUBIC)
    flat = cv2.divide(gray, np.maximum(bg, 1), scale=255)
    lo = np.percentile(flat, 1)
    flat = np.clip((flat.astype(np.float32) - lo) * 255 / max(1, 250 - lo), 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(flat, (0, 0), 1.2)
    return cv2.addWeighted(flat, 1.5, blur, -0.5, 0)


def rotate(img, quarter_turns):
    for _ in range(quarter_turns % 4):
        img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    return img
