"""Thresholding, gradient and edge detection for WellnessVision (Member 2).

Implements the segmentation / edge-detection labs:
binary thresholding, Sobel, custom Prewitt kernels (``filter2D``) and Canny,
plus the numeric metrics that feed the neural classifier.
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

import cv2
import numpy as np

from .preprocessing import standardize_size, to_grayscale_and_blur

# Canny presets requested in the roadmap: (low, high)
CANNY_PRESETS: Dict[str, Tuple[int, int]] = {
    "low": (50, 150),
    "medium": (100, 200),
    "high": (150, 250),
}

# Fixed thresholds used for the sensitivity study.
THRESHOLD_TEST_VALUES: Tuple[int, ...] = (50, 95, 127, 130)

# Prewitt kernels (3x3), built with NumPy.
PREWITT_X = np.array([[-1, 0, 1],
                      [-1, 0, 1],
                      [-1, 0, 1]], dtype=np.float32)
PREWITT_Y = np.array([[-1, -1, -1],
                      [0, 0, 0],
                      [1, 1, 1]], dtype=np.float32)


# --------------------------------------------------------------------------- #
# Thresholding
# --------------------------------------------------------------------------- #
def apply_thresholding(blurred: np.ndarray, thresh_val: float = 127,
                       invert: bool = False, otsu: bool = False) -> Tuple[float, np.ndarray]:
    """Binary thresholding: pixel > thresh -> 255 else 0 (reversed if ``invert``).

    ``otsu=True`` lets OpenCV pick the threshold automatically (``thresh_val``
    is then ignored). Returns ``(threshold_used, binary_image)``.
    """
    mode = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    if otsu:
        mode |= cv2.THRESH_OTSU
    used, binary = cv2.threshold(blurred, thresh_val, 255, mode)
    return float(used), binary


# --------------------------------------------------------------------------- #
# Gradient operators
# --------------------------------------------------------------------------- #
def sobel_edges(blurred: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sobel derivatives in X (1,0) and Y (0,1) plus gradient magnitude.

    Returns ``(grad_x, grad_y, magnitude)`` all as ``uint8`` images.
    """
    gx = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(gx, gy)
    return (cv2.convertScaleAbs(gx), cv2.convertScaleAbs(gy),
            cv2.convertScaleAbs(magnitude))


def prewitt_edges(blurred: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Prewitt gradients via ``cv2.filter2D`` with hand-made 3x3 kernels."""
    gx = cv2.filter2D(blurred, cv2.CV_64F, PREWITT_X)
    gy = cv2.filter2D(blurred, cv2.CV_64F, PREWITT_Y)
    magnitude = cv2.magnitude(gx, gy)
    return (cv2.convertScaleAbs(gx), cv2.convertScaleAbs(gy),
            cv2.convertScaleAbs(magnitude))


def canny_edges(blurred: np.ndarray, low_thresh: int = 100, high_thresh: int = 200) -> np.ndarray:
    """Multi-stage Canny edge detector with tunable hysteresis thresholds."""
    return cv2.Canny(blurred, low_thresh, high_thresh)


def canny_with_preset(blurred: np.ndarray, preset: str = "medium") -> np.ndarray:
    """Canny using one of ``CANNY_PRESETS`` ('low', 'medium', 'high')."""
    if preset not in CANNY_PRESETS:
        raise KeyError(f"Unknown Canny preset '{preset}'. Choose from {sorted(CANNY_PRESETS)}")
    low, high = CANNY_PRESETS[preset]
    return canny_edges(blurred, low, high)


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
def foreground_ratio(binary: np.ndarray) -> float:
    """Fraction of pixels that are foreground (non-zero) in a binary image."""
    return float(np.count_nonzero(binary)) / binary.size


def edge_pixel_density(edges: np.ndarray) -> float:
    """Fraction of pixels flagged as an edge."""
    return float(np.count_nonzero(edges)) / edges.size


def largest_component_mask(binary: np.ndarray) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Keep only the largest blob (the subject) and drop speckle noise.

    Returns ``(filled_mask, contour)``; ``contour`` is ``None`` if nothing found.
    """
    cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mask = np.zeros_like(binary)
    if not contours:
        return mask, None
    biggest = max(contours, key=cv2.contourArea)
    cv2.drawContours(mask, [biggest], -1, 255, thickness=cv2.FILLED)
    return mask, biggest


def asymmetry_score(mask: np.ndarray) -> float:
    """Left/right mirror mismatch of the subject, in [0, 1].

    The subject's bounding box is flipped horizontally and compared with the
    original: 0 = perfectly symmetric, 1 = no overlap at all.
    """
    ys, xs = np.nonzero(mask)
    if xs.size == 0:
        return 0.0
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1] > 0
    mismatch = np.logical_xor(crop, crop[:, ::-1]).sum()
    return float(mismatch) / (2.0 * crop.sum())


def border_irregularity(contour: Optional[np.ndarray]) -> float:
    """Border roughness in [0, 1]: how much longer the outline is than its hull.

    ``P / P_hull`` is 1.0 for any convex shape (circle, ellipse, torso) and
    grows as the border becomes ragged or notched, so it measures roughness
    independently of how elongated the subject is.
    """
    if contour is None or len(contour) < 5:
        return 0.0
    hull_perimeter = cv2.arcLength(cv2.convexHull(contour), True)
    if hull_perimeter <= 0:
        return 0.0
    ratio = cv2.arcLength(contour, True) / hull_perimeter
    return float(np.clip((ratio - 1.0) / 0.25, 0.0, 1.0))


# --------------------------------------------------------------------------- #
# Full pipeline for a single image
# --------------------------------------------------------------------------- #
def analyze_image(img: np.ndarray, blur_kernel: int = 5, canny_preset: str = "medium",
                  thresh_val: Optional[float] = None, invert: Optional[bool] = None,
                  max_side: int = 640) -> Dict[str, object]:
    """Run the whole classical pipeline and return every intermediate stage.

    Pipeline: resize -> grayscale -> Gaussian blur -> threshold -> Sobel /
    Prewitt / Canny -> metrics. When ``thresh_val`` is ``None`` Otsu picks the
    threshold. When ``invert`` is ``None`` the polarity is chosen so that the
    foreground is the smaller region (a dark mole on light skin, a dark body
    on a light wall).
    """
    img = standardize_size(img, max_side)
    gray, blurred = to_grayscale_and_blur(img, blur_kernel)

    use_otsu = thresh_val is None
    start = 0 if use_otsu else thresh_val
    if invert is None:
        used, binary = apply_thresholding(blurred, start, invert=False, otsu=use_otsu)
        if foreground_ratio(binary) > 0.5:
            used, binary = apply_thresholding(blurred, start, invert=True, otsu=use_otsu)
            invert = True
        else:
            invert = False
    else:
        used, binary = apply_thresholding(blurred, start, invert=invert, otsu=use_otsu)

    sobel_x, sobel_y, sobel_mag = sobel_edges(blurred)
    _, _, prewitt_mag = prewitt_edges(blurred)
    canny = canny_with_preset(blurred, canny_preset)

    mask, contour = largest_component_mask(binary)

    metrics = {
        "foreground_ratio": foreground_ratio(mask),
        "edge_density": edge_pixel_density(canny),
        "asymmetry": asymmetry_score(mask),
        "border_irregularity": border_irregularity(contour),
    }

    return {
        "original": img, "gray": gray, "blurred": blurred,
        "binary": binary, "mask": mask, "contour": contour,
        "sobel": sobel_mag, "prewitt": prewitt_mag, "canny": canny,
        "threshold_used": used, "inverted": bool(invert),
        "canny_pair": CANNY_PRESETS[canny_preset],
        "metrics": metrics,
    }
