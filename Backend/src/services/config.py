"""Shared configuration for the WellnessVision API and services.

Paths are resolved from this file instead of the current working directory so
the API behaves the same when it is started from the repository root, from
``Backend/`` or by a process manager.
"""
from __future__ import annotations

import os
from pathlib import Path

# .../Backend/src/services/config.py -> parents: services, src, Backend
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
OUT_DIR = DATA_DIR / "processed"
MODEL_PATH = OUT_DIR / "model_weights.npz"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

DISCLAIMER = (
    "Educational demo - not a medical device. A re-check flag is not a "
    "diagnosis; consult a professional about any health concern."
)

DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
)


def cors_origins() -> list[str]:
    """Return CORS origins from the environment (comma separated).

    ``WELLNESSVISION_CORS_ORIGINS=*`` enables every origin, which is handy for
    local prototyping but should not be used with credentialed deployments.
    """
    raw = os.getenv("WELLNESSVISION_CORS_ORIGINS")
    if raw is None:
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
