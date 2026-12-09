
"""Webcam API endpoints."""

import time
from typing import Iterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from src.api.schemas.webcam import WebcamStartRequest
from src.services.webcam_service import webcam_service


router = APIRouter(prefix="/webcam", tags=["Webcam"])


@router.get("/status")
def webcam_status():
    """Get current webcam status."""
    return webcam_service.status()


@router.post("/start")
def start_webcam(payload: WebcamStartRequest):
    """Start webcam capture."""

    try:
        return webcam_service.start(
            source=payload.source,
            low=payload.low,
            high=payload.high,
            blur_kernel=payload.blur_kernel,
        )

    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.post("/stop")
def stop_webcam():
    """Stop webcam and release resources."""
    return webcam_service.stop()


@router.post("/capture")
def capture_webcam():
    """Capture and save the latest original webcam frame."""

    try:
        path = webcam_service.capture_snapshot()

        return {
            "success": True,
            "message": "Snapshot saved successfully.",
            "path": path,
        }

    except RuntimeError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


def generate_mjpeg() -> Iterator[bytes]:
    """Generate MJPEG frames from the active webcam."""

    while webcam_service.status()["running"]:
        frame = webcam_service.get_frame()

        if frame is None:
            time.sleep(0.03)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame
            + b"\r\n"
        )

        time.sleep(0.03)


@router.get("/stream")
def webcam_stream():
    """Stream processed webcam frames using MJPEG."""

    if not webcam_service.status()["running"]:
        raise HTTPException(
            status_code=409,
            detail="Webcam is not running. Start it first.",
        )

    return StreamingResponse(
        generate_mjpeg(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
