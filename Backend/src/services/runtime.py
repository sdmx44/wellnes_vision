"""Process-wide runtime state for the API.

The original CLI created one ``SessionStore`` and one model per process.  The
API mirrors that: a single in-memory session log plus a lazily loaded, cached
neural network.  A re-entrant lock keeps concurrent requests from corrupting
the session history or retraining the model twice at once.
"""
from __future__ import annotations

import os
import threading
from typing import Optional

from ..analytics_storage import SessionStore
from . import analysis_service
from .config import MODEL_PATH

_lock = threading.RLock()
_store = SessionStore()
_model_params = None


def get_lock() -> threading.RLock:
    return _lock


def get_store() -> SessionStore:
    return _store


def reset_session() -> SessionStore:
    """Start a fresh session (same effect as launching the CLI again)."""
    global _store
    with _lock:
        _store = SessionStore()
        return _store


def get_model_params():
    """Return the cached model, training it on first use if necessary."""
    global _model_params
    with _lock:
        if _model_params is None:
            _model_params = analysis_service.load_model()
        return _model_params


def is_model_loaded() -> bool:
    return _model_params is not None


def model_file_exists() -> bool:
    return os.path.isfile(str(MODEL_PATH))


def retrain_model(n_samples: int = 400, seed: int = 0, epochs: int = 3000,
                  save: bool = True, verbose: bool = False):
    """Retrain and replace the in-memory model, returning ``(params, report)``."""
    global _model_params
    with _lock:
        params, report = analysis_service.retrain_model(
            n_samples=n_samples, seed=seed, epochs=epochs, save=save, verbose=verbose)
        _model_params = params
        return params, report


def current_model_report() -> dict:
    """Descriptive metadata plus the current cache state."""
    metadata = analysis_service.model_metadata()
    metadata.update({
        "model_path": str(MODEL_PATH),
        "model_file_exists": model_file_exists(),
        "model_loaded": is_model_loaded(),
        "parameters": {
            "n_features": 4,
            "n_hidden": 8,
            "n_outputs": 1,
        },
    })
    return metadata
