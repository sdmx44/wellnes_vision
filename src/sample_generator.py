"""Synthetic test images for WellnessVision.

No real patient photos ship with the project (privacy + licensing), so this
module draws two kinds of *synthetic* captures with known ground truth:

* ``spot``    - a dark skin-spot on a skin-toned background. Label 0 = round and
                symmetric, label 1 = lopsided with a ragged border.
* ``posture`` - a front-facing upper-body silhouette. Label 0 = level shoulders
                and centred head, label 1 = tilted shoulders and/or head lean.

The same generator produces the training set for the NumPy neural network and
the demo images in ``data/raw``. These are illustrations of the pipeline, NOT
medical data.
"""
from __future__ import annotations

import os
from typing import Iterator, Tuple

import cv2
import numpy as np

from .preprocessing import rotate_image

KINDS = ("spot", "posture")


def _background(rng: np.random.Generator, height: int, width: int,
                base_bgr: Tuple[float, float, float], noise: float) -> np.ndarray:
    """Slightly shaded, noisy background as a float image."""
    gx = np.linspace(-1, 1, width)[None, :, None]
    gy = np.linspace(-1, 1, height)[:, None, None]
    shade = rng.uniform(-12, 12) * gx + rng.uniform(-12, 12) * gy      # (h, w, 1)
    img = np.array(base_bgr, dtype=np.float64)[None, None, :] + shade
    return img + rng.normal(0.0, noise, (height, width, 3))


def _to_uint8(img: np.ndarray) -> np.ndarray:
    return np.clip(img, 0, 255).astype(np.uint8)


def _spot_image(rng: np.random.Generator, flagged: bool, size: int = 256) -> np.ndarray:
    skin = (rng.uniform(150, 185), rng.uniform(175, 205), rng.uniform(215, 240))
    img = _to_uint8(_background(rng, size, size, skin, noise=5.0))

    cx = size / 2 + rng.uniform(-12, 12)
    cy = size / 2 + rng.uniform(-12, 12)
    a = rng.uniform(40, 68)                       # semi-axis
    b = a * rng.uniform(0.8, 1.0)                 # axis-aligned ellipse => symmetric

    theta = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    radius = a * b / np.sqrt((b * np.cos(theta)) ** 2 + (a * np.sin(theta)) ** 2)

    wobble = np.ones_like(theta)
    if flagged:
        # k=1 lopsidedness (mostly left/right), k=3 lobes, k=7 ragged border.
        side = rng.choice([0.0, np.pi]) + rng.uniform(-0.6, 0.6)
        wobble += rng.uniform(0.12, 0.30) * np.cos(theta + side)
        wobble += rng.uniform(0.06, 0.18) * np.cos(3 * theta + rng.uniform(0, 2 * np.pi))
        wobble += rng.uniform(0.03, 0.08) * np.cos(7 * theta + rng.uniform(0, 2 * np.pi))
    else:
        wobble += rng.uniform(0.0, 0.03) * np.cos(3 * theta + rng.uniform(0, 2 * np.pi))
        wobble += rng.uniform(0.0, 0.015) * np.cos(5 * theta + rng.uniform(0, 2 * np.pi))
    radius = radius * wobble

    pts = np.stack([cx + radius * np.cos(theta), cy + radius * np.sin(theta)], axis=1)
    colour = (rng.uniform(20, 60), rng.uniform(40, 80), rng.uniform(70, 120))
    cv2.fillPoly(img, [np.round(pts).astype(np.int32)], colour, lineType=cv2.LINE_AA)
    return cv2.GaussianBlur(img, (3, 3), 0)


def _posture_image(rng: np.random.Generator, flagged: bool,
                   width: int = 320, height: int = 420) -> np.ndarray:
    wall = rng.uniform(215, 238)
    img = _to_uint8(_background(rng, height, width, (wall, wall, wall + 3), noise=4.0))

    cx = width / 2 + rng.uniform(-6, 6)
    shoulder_y = 175 + rng.uniform(-8, 8)
    sign = rng.choice([-1.0, 1.0])

    if flagged:
        mode = rng.choice(["tilt", "lean", "both"])
        tilt = sign * rng.uniform(16, 34) if mode in ("tilt", "both") else sign * rng.uniform(0, 4)
        lean = rng.choice([-1.0, 1.0]) * rng.uniform(14, 30) if mode in ("lean", "both") \
            else rng.uniform(-3, 3)
    else:
        tilt = sign * rng.uniform(0, 5)
        lean = rng.uniform(-4, 4)

    left = (cx - 95, shoulder_y - tilt / 2)
    right = (cx + 95, shoulder_y + tilt / 2)
    colour = (rng.uniform(35, 65), rng.uniform(35, 60), rng.uniform(30, 55))

    torso = np.array([left, right, (cx + 65, height - 5), (cx - 65, height - 5)], dtype=np.float64)
    cv2.fillPoly(img, [np.round(torso).astype(np.int32)], colour, lineType=cv2.LINE_AA)
    for shoulder in (left, right):
        cv2.circle(img, (int(round(shoulder[0])), int(round(shoulder[1]))), 14, colour, -1, cv2.LINE_AA)
    cv2.rectangle(img, (int(cx - 14), 120), (int(cx + 14), int(shoulder_y)), colour, -1)
    cv2.circle(img, (int(round(cx + lean)), 85), 38, colour, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(img, (3, 3), 0)


def generate_image(kind: str, flagged: bool, rng: np.random.Generator) -> np.ndarray:
    """Draw one synthetic capture of ``kind`` ('spot' or 'posture')."""
    if kind == "spot":
        return _spot_image(rng, flagged)
    if kind == "posture":
        return _posture_image(rng, flagged)
    raise ValueError(f"kind must be one of {KINDS}, got '{kind}'")


def generate_dataset(n_samples: int, seed: int = 0) -> Iterator[Tuple[np.ndarray, int, str]]:
    """Yield ``n_samples`` balanced ``(image, label, kind)`` triples."""
    rng = np.random.default_rng(seed)
    for i in range(n_samples):
        label = i % 2
        kind = KINDS[(i // 2) % len(KINDS)]
        yield generate_image(kind, bool(label), rng), label, kind


def write_sample_images(out_dir: str, seed: int = 2024) -> list:
    """Write the demo images used by the README into ``out_dir``.

    Filenames encode the ground truth (``clear`` / ``flag``) so the app can
    report accuracy on them. Returns the list of written paths.
    """
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(seed)
    written = []

    plan = [("spot", False, 3), ("spot", True, 3), ("posture", False, 2), ("posture", True, 3)]
    for kind, flagged, count in plan:
        tag = "flag" if flagged else "clear"
        for i in range(1, count + 1):
            path = os.path.join(out_dir, f"{kind}_{tag}_{i:02d}.png")
            cv2.imwrite(path, generate_image(kind, flagged, rng))
            written.append(path)

    # A level posture photo taken with the camera rolled 12 degrees: it needs
    # rotate_image(img, -12) before analysis (demonstrates warpAffine).
    tilted = rotate_image(_posture_image(rng, flagged=False), 12)
    path = os.path.join(out_dir, "posture_camera_tilt_12deg.png")
    cv2.imwrite(path, tilted)
    written.append(path)
    return written
