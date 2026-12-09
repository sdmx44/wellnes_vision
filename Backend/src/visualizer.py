"""Matplotlib charts for WellnessVision (Member 4).

Every function accepts ``save_path`` (PNG) and ``show`` (open a window). When
no display is available (SSH, CI, containers) the Agg backend is selected
automatically so saving still works.
"""
from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence

import matplotlib

if sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
    matplotlib.use("Agg")

import cv2  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .segmentation_edges import (  # noqa: E402
    CANNY_PRESETS, THRESHOLD_TEST_VALUES, apply_thresholding, canny_edges,
    edge_pixel_density, foreground_ratio,
)

CLEAR_COLOR = "#2a6fdb"     # blue
FLAG_COLOR = "#d9480f"      # orange: colour-blind safe against blue
NEUTRAL_COLOR = "#6b7280"


def _finish(fig, save_path: Optional[str], show: bool) -> None:
    fig.tight_layout()
    if save_path:
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        fig.savefig(save_path, dpi=130, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def _rgb(img: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else img


def _show(ax, img: np.ndarray, title: str) -> None:
    ax.imshow(_rgb(img), cmap="gray" if img.ndim == 2 else None, vmin=0, vmax=255)
    ax.set_title(title, fontsize=10)
    ax.axis("off")


# --------------------------------------------------------------------------- #
def plot_processing_grid(analysis: Dict[str, object], title: str = "",
                         save_path: Optional[str] = None, show: bool = False) -> None:
    """2x4 grid: Original, Gray, Blur, Binary, Sobel, Prewitt, Canny, Histogram."""
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.5))
    panels = [
        ("Original", analysis["original"]),
        ("Grayscale", analysis["gray"]),
        ("Gaussian blur", analysis["blurred"]),
        (f"Binary (T={analysis['threshold_used']:.0f})", analysis["binary"]),
        ("Sobel magnitude", analysis["sobel"]),
        ("Prewitt magnitude", analysis["prewitt"]),
        (f"Canny {analysis['canny_pair']}", analysis["canny"]),
    ]
    for ax, (name, img) in zip(axes.flat, panels):
        _show(ax, img, name)

    ax = axes.flat[7]
    ax.hist(analysis["gray"].ravel(), bins=64, range=(0, 255), color=NEUTRAL_COLOR)
    ax.axvline(analysis["threshold_used"], color=FLAG_COLOR, linewidth=2,
               label="threshold")
    ax.set_title("Gray-level histogram", fontsize=10)
    ax.set_xlabel("intensity")
    ax.set_ylabel("pixels")
    ax.legend(frameon=False)
    if title:
        fig.suptitle(title, fontsize=13, fontweight="bold")
    _finish(fig, save_path, show)


def plot_threshold_sensitivity(blurred: np.ndarray,
                               values: Sequence[int] = THRESHOLD_TEST_VALUES,
                               save_path: Optional[str] = None, show: bool = False) -> None:
    """Binary result and foreground ratio for several fixed thresholds."""
    fig, axes = plt.subplots(2, len(values), figsize=(3.4 * len(values), 6.4),
                             gridspec_kw={"height_ratios": [3, 1.4]})
    for col, value in enumerate(values):
        _, binary = apply_thresholding(blurred, value)
        _show(axes[0, col], binary, f"T = {value}")
        ratio = foreground_ratio(binary)
        axes[1, col].bar(["foreground"], [ratio * 100], color=CLEAR_COLOR)
        axes[1, col].set_ylim(0, 100)
        axes[1, col].set_ylabel("% pixels")
        axes[1, col].text(0, ratio * 100 + 3, f"{ratio * 100:.1f}%", ha="center")
    fig.suptitle("Threshold sensitivity (THRESH_BINARY)", fontweight="bold")
    _finish(fig, save_path, show)


def plot_canny_presets(blurred: np.ndarray, save_path: Optional[str] = None,
                       show: bool = False) -> None:
    """Compare the low / medium / high Canny presets."""
    fig, axes = plt.subplots(1, len(CANNY_PRESETS), figsize=(11, 4.2))
    for ax, (name, (low, high)) in zip(np.atleast_1d(axes), CANNY_PRESETS.items()):
        edges = canny_edges(blurred, low, high)
        _show(ax, edges, f"{name} ({low}, {high})\nedge density {edge_pixel_density(edges) * 100:.2f}%")
    fig.suptitle("Canny threshold presets", fontweight="bold")
    _finish(fig, save_path, show)


def plot_metric_bars(records: List[dict], save_path: Optional[str] = None,
                     show: bool = False) -> None:
    """Per-image foreground ratio / edge density, and re-check probability."""
    if not records:
        return
    names = [r["image"] for r in records]
    x = np.arange(len(names))
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(max(8, 0.9 * len(names) + 3), 8), sharex=True)

    width = 0.38
    top.bar(x - width / 2, [r["metrics"]["foreground_ratio"] * 100 for r in records],
            width, label="foreground %", color=CLEAR_COLOR)
    top.bar(x + width / 2, [r["metrics"]["edge_density"] * 100 for r in records],
            width, label="edge density %", color=NEUTRAL_COLOR)
    top.set_ylabel("% of pixels")
    top.set_title("Extracted image metrics", fontsize=11)
    top.legend(frameon=False)

    probs = [r["result"]["probability"] for r in records]
    colors = [FLAG_COLOR if r["result"]["label"] == 1 else CLEAR_COLOR for r in records]
    bottom.bar(x, probs, color=colors)
    bottom.axhline(0.5, color="black", linestyle="--", linewidth=1)
    bottom.set_ylim(0, 1.05)
    bottom.set_ylabel("re-check probability")
    bottom.set_title("Neural network score (orange = re-check, blue = clear)", fontsize=11)
    bottom.set_xticks(x)
    bottom.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    _finish(fig, save_path, show)


def plot_session_trend(records: List[dict], save_path: Optional[str] = None,
                       show: bool = False) -> None:
    """Line chart of the re-check probability across the session."""
    if not records:
        return
    ids = [r["id"] for r in records]
    probs = [r["result"]["probability"] for r in records]
    asym = [min(r["metrics"]["asymmetry"] / 0.15, 1.0) for r in records]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(ids, probs, marker="o", color=FLAG_COLOR, label="re-check probability")
    ax.plot(ids, asym, marker="s", linestyle="--", color=CLEAR_COLOR,
            label="asymmetry (scaled 0-1)")
    ax.axhline(0.5, color="black", linewidth=1, linestyle=":")
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlabel("capture # in session")
    ax.set_ylabel("score")
    ax.set_title("Wellness trend across the session", fontweight="bold")
    ax.legend(frameon=False)
    _finish(fig, save_path, show)


def plot_training_loss(losses: Sequence[float], save_path: Optional[str] = None,
                       show: bool = False) -> None:
    """Binary cross-entropy against epoch."""
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(losses, color=CLEAR_COLOR)
    ax.set_yscale("log")
    ax.set_xlabel("epoch")
    ax.set_ylabel("binary cross-entropy (log)")
    ax.set_title("Neural network training loss", fontweight="bold")
    _finish(fig, save_path, show)


def save_session_charts(records: List[dict], out_dir: str, show: bool = False) -> List[str]:
    """Write the session-level charts and return their paths."""
    paths = []
    for name, func in (("metrics_by_image.png", plot_metric_bars),
                       ("session_trend.png", plot_session_trend)):
        path = os.path.join(out_dir, name)
        func(records, save_path=path, show=show)
        if records:
            paths.append(path)
    return paths
