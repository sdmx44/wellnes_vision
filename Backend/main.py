"""WellnessVision REST API.

Educational visual wellness & posture / skin-boundary analyzer, exposed as a
FastAPI service.  The original computer-vision workflows live unchanged in
``src/services/analysis_service.py``; this module wires them to HTTP routers.

Run with::

    uvicorn main:app --reload
    # or
    python main.py

Interactive documentation: http://localhost:8000/docs
"""
from __future__ import annotations

import logging
import os

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.routes import analysis, model, samples, session, system
from src.services.config import DISCLAIMER, cors_origins
from src.api.routes import analysis, model, samples, session, system, webcam

logger = logging.getLogger("wellnessvision")

VERSION = "1.0.0"

OPENAPI_TAGS = [
    {"name": "System", "description": "Health check and pipeline configuration."},
    {"name": "Analysis", "description": "Single-image and batch-folder analysis."},
    {"name": "Model", "description": "Neural-network status, retraining and metric scoring."},
    {"name": "Session", "description": "Session records, summaries, charts and exports."},
    {"name": "Samples", "description": "Synthetic sample-image generation and listing."},
]

app = FastAPI(
    title="WellnessVision API",
    version=VERSION,
    description=(
        "## WellnessVision\n"
        "A first-pass visual self-check for skin-spot shape and upper-body "
        "posture. The API exposes the original OpenCV pipeline and the "
        "from-scratch NumPy neural network as REST endpoints.\n\n"
        f"> **{DISCLAIMER}**\n\n"
        "All endpoints are also documented interactively at `/docs` and "
        "`/redoc`; the machine-readable schema is at `/openapi.json`."
    ),
    openapi_tags=OPENAPI_TAGS,
)

_origins = cors_origins()
_allow_all = "*" in _origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=not _allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

API_PREFIX = "/api/v1"
app.include_router(system.router, prefix=API_PREFIX)
app.include_router(analysis.router, prefix=API_PREFIX)
app.include_router(model.router, prefix=API_PREFIX)
app.include_router(session.router, prefix=API_PREFIX)
app.include_router(samples.router, prefix=API_PREFIX)
app.include_router(webcam.router, prefix=API_PREFIX)


@app.get("/", tags=["System"], summary="API landing page")
def root() -> dict:
    """Small discovery document for humans and simple clients."""
    return {
        "service": "WellnessVision API",
        "version": VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "api_prefix": API_PREFIX,
        "disclaimer": DISCLAIMER,
        "endpoints": {
            "analysis": [
                f"{API_PREFIX}/analysis/image/path",
                f"{API_PREFIX}/analysis/image/upload",
                f"{API_PREFIX}/analysis/batch",
            ],
            "model": [
                f"{API_PREFIX}/model/info",
                f"{API_PREFIX}/model/retrain",
                f"{API_PREFIX}/model/classify",
            ],
            "session": [
                f"{API_PREFIX}/session/summary",
                f"{API_PREFIX}/session/records",
                f"{API_PREFIX}/session/export/json",
                f"{API_PREFIX}/session/export/csv",
                f"{API_PREFIX}/session/charts",
            ],
            "samples": [
                f"{API_PREFIX}/samples/generate",
                f"{API_PREFIX}/samples/images",
            ],
            "system": [f"{API_PREFIX}/health", f"{API_PREFIX}/config"],
        },
    }


@app.exception_handler(FileNotFoundError)
async def file_not_found_handler(_request: Request, exc: FileNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc), "error": "not_found"},
    )


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc), "error": "invalid_input"},
    )


@app.exception_handler(KeyError)
async def key_error_handler(_request: Request, exc: KeyError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": f"Invalid key: {exc}", "error": "invalid_key"},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": jsonable_encoder(exc.errors()),
            "error": "validation_error",
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled API error", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error.", "error": "internal_error"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
    )
