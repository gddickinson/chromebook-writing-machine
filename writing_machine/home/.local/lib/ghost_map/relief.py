"""Shaded relief: hills and mountains lit from the north-west, laid over the land colours.

The data (relief.npz, from Natural Earth SR_50M, public domain) is a plate carree grey image, 8192 x 4096 (+ smaller copies),
where 206 means flat. For each screen pixel (worked out at half resolution, then doubled, to keep the
Celeron quick) the image is sampled bilinearly and turned into a brightness factor, which multiplies only
pixels that still have one of the given land colours. Lines and labels are drawn afterwards.
"""
import os

import numpy as np
import pygame

FLAT = 206.0


class Relief:
    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, "relief.npz")
        self.levels, self.tried = None, False

    def load(self):
        """The image plus averaged copies at 1/2, 1/4 and 1/8 size (made by build_data.py), so zoomed-out views
        are smooth, not grainy."""
        if not self.tried:
            self.tried = True
            if os.path.exists(self.path):
                with np.load(self.path) as f:
                    self.levels = [f[f"v{i}"] for i in range(4)]
        return self.levels

    def factor(self, view):
        """(h2, w2) brightness factors for the view, at half resolution."""
        data = self.levels[-1]
        for level in self.levels:                     # the largest copy with no more than ~2 pixels per sample
            if level.shape[1] <= view.scale:
                data = level
                break
        H, W = data.shape
        w2, h2 = (view.w + 1) // 2, (view.h + 1) // 2
        mx = view.cx + (np.arange(w2) * 2 + 1 - view.w / 2) / view.scale
        my = np.clip(view.cy + (np.arange(h2) * 2 + 1 - view.h / 2) / view.scale, 0.0, 1.0)
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * my))))
        fx = (mx % 1.0) * W - 0.5
        fy = np.clip((90.0 - lat) / 180.0 * H - 0.5, 0, H - 1.001)
        x0 = np.floor(fx).astype(np.int64)
        tx = (fx - x0).astype(np.float32)[None, :]
        x0 %= W
        x1 = (x0 + 1) % W
        y0 = np.floor(fy).astype(np.int64)
        ty = (fy - y0).astype(np.float32)[:, None]
        y1 = y0 + 1
        top = data[y0[:, None], x0[None, :]] * (1 - tx) + data[y0[:, None], x1[None, :]] * tx
        bottom = data[y1[:, None], x0[None, :]] * (1 - tx) + data[y1[:, None], x1[None, :]] * tx
        v = top * (1 - ty) + bottom * ty
        return np.clip(1 + (v - FLAT) / FLAT * strength(view.zoom), 0.5, 1.45)

    def apply(self, surface, view, colours):
        """Shade every pixel of the surface whose colour is one of `colours`."""
        if self.load() is None:
            return
        f = self.factor(view)
        f = np.repeat(np.repeat(f, 2, axis=0), 2, axis=1)[:view.h, :view.w].T     # (w, h), like pixels3d
        px = pygame.surfarray.pixels3d(surface)
        mask = np.zeros(px.shape[:2], bool)
        for c in colours:
            mask |= (px[:, :, 0] == c[0]) & (px[:, :, 1] == c[1]) & (px[:, :, 2] == c[2])
        px[mask] = np.clip(px[mask] * f[mask][:, None], 0, 255).astype(np.uint8)
        del px                                                     # unlock the surface


def strength(zoom):
    """Strong when zoomed out (whole ranges), gentler close in (the image is ~4 km per pixel)."""
    if zoom < 4:
        return 0.7 + 0.3 * max(0.0, zoom - 1)
    return 1.6 if zoom < 6 else max(0.6, 1.6 - (zoom - 6) * 0.25)
