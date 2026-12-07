"""Image preprocessing for WellnessVision (Member 1).

Covers the "Image Fundamentals & Manipulation" and "Noise Reduction" labs:
reading an image as a NumPy matrix, inspecting its shape / channels / dtype,
rotating a tilted capture around its centre, converting BGR -> Grayscale and
smoothing with a Gaussian blur.
"""
from __future__ import annotations

import os
from typing import Tuple

import cv2
import numpy as np

# ((width, height), channels, dtype-name) -- a tuple, so it is immutable.
ImageInfo = Tuple[Tuple[int, int], int, str]


def load_and_inspect(path: str, verbose: bool = False) -> Tuple[np.ndarray, ImageInfo]:
    """Read an image from disk and report its basic properties.

    Returns ``(img, info)`` where ``info = ((width, height), channels, dtype)``.
    Raises ``FileNotFoundError`` / ``ValueError`` instead of silently returning
    ``None`` (the classic ``cv2.imread`` pitfall).
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image path does not exist: {path}")

    img = cv2.imread(path)  # BGR, uint8
    if img is None or img.size == 0:
        raise ValueError(f"File could not be decoded as an image: {path}")

    height, width = img.shape[:2]
    channels = 1 if img.ndim == 2 else img.shape[2]
    info: ImageInfo = ((width, height), channels, str(img.dtype))

    if verbose:
        print(f"[load] {os.path.basename(path)}: "
              f"{width}x{height}px, {channels} channels, dtype={img.dtype}, "
              f"shape={img.shape}")
    return img, info


def standardize_size(img: np.ndarray, max_side: int = 640) -> np.ndarray:
    """Down-scale so the longest side is at most ``max_side`` (never up-scales).

    Keeps edge/threshold metrics comparable between phone photos and webcam
    frames of very different resolutions.
    """
    height, width = img.shape[:2]
    longest = max(height, width)
    if longest <= max_side:
        return img
    scale = max_side / float(longest)
    new_size = (max(1, int(round(width * scale))), max(1, int(round(height * scale))))
    return cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)


def rotate_image(img: np.ndarray, angle: float, scale: float = 1.0) -> np.ndarray:
    """Rotate ``img`` by ``angle`` degrees around its centre (CCW if positive).

    Uses ``getRotationMatrix2D`` + ``warpAffine``. Border pixels are replicated
    (instead of filled black) so the empty corners do not fake a dark region
    that would later be mistaken for foreground by the thresholding step.
    """
    height, width = img.shape[:2]
    center = (width / 2.0, height / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle, scale)
    return cv2.warpAffine(
        img, matrix, (width, height),
        flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE,
    )


def to_grayscale_and_blur(img: np.ndarray, kernel_size: int = 5) -> Tuple[np.ndarray, np.ndarray]:
    """Convert BGR -> Grayscale, then apply a Gaussian blur.

    ``kernel_size`` must be odd and positive; even values are bumped up by one.
    Returns ``(gray, blurred)``.
    """
    if kernel_size < 1:
        raise ValueError("kernel_size must be >= 1")
    if kernel_size % 2 == 0:
        kernel_size += 1

    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)
    return gray, blurred
