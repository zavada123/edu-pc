"""Compares a render of the model with a reference photo by their edges.

Needs only numpy and Pillow (no Blender), so it also runs on its own:

    python edges.py photo.jpg render.png out_prefix

Both images are cut to the part (the photo by its plain background, the render by its alpha) and scaled
to the same size. Then thin edges are found in each, and:
- precision: the share of model edges with a photo edge within TOLERANCE_PX (does the model invent lines?),
- recall: the share of photo edges with a model edge within TOLERANCE_PX (does the model miss lines?),
- silhouette IoU: how well the outlines cover each other,
- aspect: the width / height of the photo's part against the model's (a proportion error shows here first).

The overlay shows photo edges in magenta, model edges in cyan and edges that agree in yellow.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image

WIDTH = 800
TOLERANCE_PX = 2
EDGE_PERCENTILE = 88.0
BACKGROUND_DISTANCE = 40.0
BLUR_SIGMA = 1.2

Box = tuple[int, int, int, int]


@dataclass(frozen=True)
class Score:
    precision: float
    recall: float
    f1: float
    silhouette_iou: float
    photo_aspect: float
    model_aspect: float


def _bbox(mask: np.ndarray) -> Box:
    rows = np.where(mask.mean(axis=1) > 0.005)[0]
    cols = np.where(mask.mean(axis=0) > 0.005)[0]
    if rows.size == 0 or cols.size == 0:
        return (0, 0, mask.shape[1], mask.shape[0])
    return (int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1)


def photo_mask(rgb: np.ndarray) -> np.ndarray:
    """The part in a photo on a plain background: pixels far in colour from the median border colour."""
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    return np.linalg.norm(rgb - bg, axis=2) > BACKGROUND_DISTANCE


def _blur(gray: np.ndarray, sigma: float) -> np.ndarray:
    radius = max(1, int(sigma * 3))
    x = np.arange(-radius, radius + 1)
    k = np.exp(-(x**2) / (2 * sigma**2))
    k /= k.sum()
    out = np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), 1, gray)
    return np.apply_along_axis(lambda c: np.convolve(c, k, mode="same"), 0, out)


def edges(gray: np.ndarray) -> np.ndarray:
    """Thin (about 1 px) edges: Sobel gradient, non-maximum suppression, a percentile threshold."""
    g = _blur(gray, BLUR_SIGMA)
    p = np.pad(g, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    mag = np.hypot(gx, gy)
    angle = (np.rad2deg(np.arctan2(gy, gx)) + 180) % 180
    m = np.pad(mag, 1)
    neighbours = {
        0: (m[1:-1, :-2], m[1:-1, 2:]),
        45: (m[:-2, 2:], m[2:, :-2]),
        90: (m[:-2, 1:-1], m[2:, 1:-1]),
        135: (m[:-2, :-2], m[2:, 2:]),
    }
    sector = (np.round(angle / 45) * 45) % 180
    keep = np.zeros_like(mag, dtype=bool)
    for deg, (a, b) in neighbours.items():
        here = sector == deg
        keep |= here & (mag >= a) & (mag >= b)
    strong = mag[mag > 0]
    if strong.size == 0:
        return np.zeros_like(keep)
    return keep & (mag > np.percentile(strong, EDGE_PERCENTILE))


def _dilate(mask: np.ndarray, r: int) -> np.ndarray:
    out = mask.copy()
    h, w = mask.shape
    p = np.pad(mask, r)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= p[r + dy : r + dy + h, r + dx : r + dx + w]
    return out


def _gray(rgb: np.ndarray) -> np.ndarray:
    return rgb @ np.array([0.299, 0.587, 0.114])


def load_pair(photo_path: Path, render_path: Path, crop: Box | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float, float]:
    """Cuts and scales both images to the same size. Returns photo rgb, render rgb, both masks and both aspects."""
    photo = np.asarray(Image.open(photo_path).convert("RGB"), dtype=float)
    full_mask = photo_mask(photo)
    x0, y0, x1, y1 = crop if crop is not None else _bbox(full_mask)
    photo = photo[y0:y1, x0:x1]
    mask = full_mask[y0:y1, x0:x1]
    rgba = np.asarray(Image.open(render_path).convert("RGBA"), dtype=float)
    rx0, ry0, rx1, ry1 = _bbox(rgba[:, :, 3] > 8)
    rgba = rgba[ry0:ry1, rx0:rx1]
    model_aspect = rgba.shape[1] / rgba.shape[0]
    photo_aspect = photo.shape[1] / photo.shape[0]
    size = (WIDTH, max(16, round(WIDTH / model_aspect)))
    p = np.asarray(Image.fromarray(photo.astype(np.uint8)).resize(size, Image.LANCZOS), dtype=float)
    pmask = np.asarray(Image.fromarray(mask).resize(size, Image.NEAREST), dtype=bool)
    r = np.asarray(Image.fromarray(rgba.astype(np.uint8), "RGBA").resize(size, Image.LANCZOS), dtype=float)
    alpha = r[:, :, 3:4] / 255
    grey = np.full_like(r[:, :, :3], 128.0)
    r_rgb = r[:, :, :3] * alpha + grey * (1 - alpha)
    return p, r_rgb, pmask, alpha[:, :, 0] > 0.5, photo_aspect, model_aspect


def compare(photo_path: Path, render_path: Path, out_prefix: Path, crop: Box | None = None) -> Score:
    """Writes `<out_prefix>_overlay.png` and `<out_prefix>_side.png` and returns the score."""
    p, r, pmask, rmask, photo_aspect, model_aspect = load_pair(photo_path, render_path, crop)
    pe = edges(_gray(p))
    re_ = edges(_gray(r)) | (rmask ^ _dilate(rmask, 1))
    pe_near = _dilate(pe, TOLERANCE_PX)
    re_near = _dilate(re_, TOLERANCE_PX)
    precision = float((re_ & pe_near).sum() / max(1, re_.sum()))
    recall = float((pe & re_near).sum() / max(1, pe.sum()))
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    iou = float((pmask & rmask).sum() / max(1, (pmask | rmask).sum()))

    base = (_gray(p)[:, :, None] * 0.35).repeat(3, axis=2)
    overlay = base.copy()
    overlay[pe] = (255, 0, 255)
    overlay[re_] = (0, 255, 255)
    overlay[(re_ & pe_near) | (pe & re_near)] = (255, 230, 0)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(overlay.astype(np.uint8)).save(f"{out_prefix}_overlay.png")
    gap = np.full((p.shape[0], 12, 3), 255.0)
    side = np.concatenate([p, gap, r, gap, overlay], axis=1)
    Image.fromarray(side.astype(np.uint8)).save(f"{out_prefix}_side.png")
    return Score(round(precision, 3), round(recall, 3), round(f1, 3), round(iou, 3), round(photo_aspect, 3), round(model_aspect, 3))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: python edges.py PHOTO RENDER OUT_PREFIX")
    print(json.dumps(asdict(compare(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))), indent=2))
