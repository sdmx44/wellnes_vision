"""Real-time webcam edge viewer for WellnessVision (Member 1).

Live pipeline: frame -> Grayscale -> Gaussian blur -> Canny, with the Original
and Edges windows shown side by side. Press ``q`` to quit, ``s`` to save a
snapshot into ``data/raw`` (so it can be analysed from the menu afterwards).
Two trackbars tune the Canny thresholds live.
"""
from __future__ import annotations

import os
import time
from typing import Optional, Tuple, Union

import cv2
import numpy as np

from .preprocessing import to_grayscale_and_blur
from .segmentation_edges import canny_edges, edge_pixel_density

WINDOW = "WellnessVision - Original | Canny edges  (q = quit, s = snapshot)"


def process_frame(frame: np.ndarray, low: int = 100, high: int = 200,
                  blur_kernel: int = 5) -> Tuple[np.ndarray, np.ndarray, float]:
    """Pure function (testable without a camera).

    Returns ``(side_by_side_bgr, edges, edge_density)``.
    """
    if high < low:                      # keep hysteresis thresholds ordered
        low, high = high, low
    _, blurred = to_grayscale_and_blur(frame, blur_kernel)
    edges = canny_edges(blurred, low, high)
    density = edge_pixel_density(edges)
    edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    stacked = np.hstack([frame, edges_bgr])
    label = f"Canny ({low},{high})  edge density {density * 100:.2f}%"
    cv2.putText(stacked, label, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (0, 255, 0), 2, cv2.LINE_AA)
    return stacked, edges, density


def run_webcam(source: Union[int, str] = 0, low: int = 100, high: int = 200,
               blur_kernel: int = 5, snapshot_dir: str = os.path.join("data", "raw"),
               max_frames: Optional[int] = None) -> bool:
    """Open the camera (or a video file) and show the live edge view.

    Returns ``False`` if the source could not be opened, ``True`` after a
    normal exit. ``max_frames`` stops automatically (useful for demos / tests).
    """
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"[webcam] Could not open video source: {source!r}. "
              "Check that a camera is connected and not in use by another app.")
        return False

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.createTrackbar("Canny low", WINDOW, low, 255, lambda _v: None)
    cv2.createTrackbar("Canny high", WINDOW, high, 255, lambda _v: None)

    frames = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[webcam] No more frames from the source.")
                break

            cur_low = cv2.getTrackbarPos("Canny low", WINDOW)
            cur_high = cv2.getTrackbarPos("Canny high", WINDOW)
            view, _edges, _density = process_frame(frame, cur_low, cur_high, blur_kernel)
            cv2.imshow(WINDOW, view)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("s"):
                os.makedirs(snapshot_dir, exist_ok=True)
                path = os.path.join(snapshot_dir, f"webcam_{time.strftime('%Y%m%d_%H%M%S')}.png")
                cv2.imwrite(path, frame)
                print(f"[webcam] Snapshot saved: {path}")

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    return True


if __name__ == "__main__":
    run_webcam()
