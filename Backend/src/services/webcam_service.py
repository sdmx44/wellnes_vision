
"""Thread-safe webcam capture and frame processing service."""
from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

import cv2
import numpy as np

from ..preprocessing import to_grayscale_and_blur
from ..segmentation_edges import canny_edges, edge_pixel_density
from .config import RAW_DIR


class WebcamService:
    """Manage one camera and expose its latest processed frame."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._stop_event = threading.Event()

        self._capture: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None

        self._latest_frame: Optional[np.ndarray] = None
        self._latest_processed: Optional[np.ndarray] = None
        self._latest_jpeg: Optional[bytes] = None
        self._latest_metrics: dict = {}

        self._source: Optional[Union[int, str]] = None
        self._low = 100
        self._high = 200
        self._blur_kernel = 5
        self._started_at: Optional[float] = None
        self._error: Optional[str] = None

    @staticmethod
    def process_frame(
        frame: np.ndarray,
        low: int = 100,
        high: int = 200,
        blur_kernel: int = 5,
    ) -> tuple[np.ndarray, np.ndarray, float]:
        """Return side-by-side original/edges, edges and edge density."""

        if high < low:
            low, high = high, low

        if blur_kernel < 1 or blur_kernel % 2 == 0:
            raise ValueError("blur_kernel must be a positive odd number.")

        _, blurred = to_grayscale_and_blur(frame, blur_kernel)
        edges = canny_edges(blurred, low, high)
        density = edge_pixel_density(edges)

        edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        view = np.hstack((frame, edges_bgr))

        cv2.putText(
            view,
            f"Canny ({low},{high}) | Edge density: {density * 100:.2f}%",
            (10, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
            cv2.LINE_AA,
        )

        return view, edges, density

    def start(
        self,
        source: Union[int, str] = 0,
        low: int = 100,
        high: int = 200,
        blur_kernel: int = 5,
    ) -> dict:
        """Open a camera and start the background capture thread."""

        if not 0 <= low <= 255 or not 0 <= high <= 255:
            raise ValueError("Canny thresholds must be between 0 and 255.")

        if blur_kernel < 1 or blur_kernel % 2 == 0:
            raise ValueError("blur_kernel must be a positive odd number.")

        with self._lock:
            if self._capture is not None:
                return self.status()

            capture = cv2.VideoCapture(source)

            if not capture.isOpened():
                capture.release()
                raise RuntimeError(
                    f"Could not open camera source: {source!r}"
                )

            self._capture = capture
            self._source = source
            self._low = low
            self._high = high
            self._blur_kernel = blur_kernel

            self._latest_frame = None
            self._latest_processed = None
            self._latest_jpeg = None
            self._latest_metrics = {}
            self._error = None

            self._started_at = time.time()
            self._stop_event.clear()

            self._thread = threading.Thread(
                target=self._capture_loop,
                args=(capture,),
                name="wellnessvision-webcam",
                daemon=True,
            )
            self._thread.start()

            return self.status()

    def _capture_loop(self, capture: cv2.VideoCapture) -> None:
        """Continuously read and process frames."""

        try:
            while not self._stop_event.is_set():
                ok, frame = capture.read()

                if not ok or frame is None:
                    with self._lock:
                        self._error = "Camera stopped returning frames."
                    break

                view, edges, density = self.process_frame(
                    frame,
                    self._low,
                    self._high,
                    self._blur_kernel,
                )

                encoded, buffer = cv2.imencode(
                    ".jpg",
                    view,
                    [cv2.IMWRITE_JPEG_QUALITY, 85],
                )

                if not encoded:
                    continue

                with self._lock:
                    self._latest_frame = frame.copy()
                    self._latest_processed = view
                    self._latest_jpeg = buffer.tobytes()
                    self._latest_metrics = {
                        "width": int(frame.shape[1]),
                        "height": int(frame.shape[0]),
                        "edge_density": float(density),
                    }

        except Exception as exc:
            with self._lock:
                self._error = str(exc)

    def get_frame(self) -> Optional[bytes]:
        """Return the latest processed frame as JPEG bytes."""

        with self._lock:
            return self._latest_jpeg

    def get_metrics(self) -> dict:
        """Return metadata for the latest frame."""

        with self._lock:
            return dict(self._latest_metrics)

    def capture_snapshot(self) -> str:
        """Save the latest original frame into data/raw."""

        with self._lock:
            if self._latest_frame is None:
                raise RuntimeError("No camera frame is available yet.")

            frame = self._latest_frame.copy()

        Path(RAW_DIR).mkdir(parents=True, exist_ok=True)

        filename = f"webcam_{datetime.now():%Y%m%d_%H%M%S_%f}.png"
        path = Path(RAW_DIR) / filename

        if not cv2.imwrite(str(path), frame):
            raise RuntimeError("Failed to save webcam snapshot.")

        return str(path)

    def status(self) -> dict:
        """Return the current camera state."""

        with self._lock:
            running = (
                self._capture is not None
                and self._thread is not None
                and self._thread.is_alive()
                and not self._stop_event.is_set()
            )

            return {
                "running": running,
                "source": self._source,
                "started_at": self._started_at,
                "has_frame": self._latest_frame is not None,
                "metrics": dict(self._latest_metrics),
                "error": self._error,
            }

    def stop(self) -> dict:
        """Stop capture and release camera resources."""

        with self._lock:
            if self._capture is None:
                return self.status()

            self._stop_event.set()
            thread = self._thread
            capture = self._capture

        if thread is not None:
            thread.join(timeout=3.0)

        if thread is not None and thread.is_alive():
            with self._lock:
                self._error = "Camera capture thread did not stop in time."
            return self.status()

        with self._lock:
            capture.release()
            self._capture = None
            self._thread = None
            self._source = None
            self._started_at = None
            self._latest_frame = None
            self._latest_processed = None
            self._latest_jpeg = None
            self._latest_metrics = {}
            self._stop_event.clear()

            return self.status()


webcam_service = WebcamService()
