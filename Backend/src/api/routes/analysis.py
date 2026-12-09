"""Image-analysis endpoints (single image, batch folder and live frame)."""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional

import cv2
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ...services import analysis_service, runtime
from ...services.config import DISCLAIMER, IMAGE_EXTENSIONS, OUT_DIR
from ..schemas.analysis import (
    BatchAnalysisRequest,
    BatchAnalysisResponse,
    CannyPreset,
    PathAnalysisRequest,
    SampleAccuracy,
    SkippedImage,
)
from ..schemas.common import AnalysisResponse
from ..serializers import serialize_analysis

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def _resolve_out_dir(value: Optional[str]) -> str:
    return str(value) if value else str(OUT_DIR)


def _validate_extension(filename: str) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix and suffix not in IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=(f"Unsupported image extension '{suffix}'. "
                    f"Allowed: {sorted(IMAGE_EXTENSIONS)}"),
        )


def _encode_png(image) -> str:
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("Could not encode the processed frame as PNG.")
    return base64.b64encode(buffer.tobytes()).decode("ascii")


def _analysis_response(detailed: dict) -> dict:
    payload = serialize_analysis(detailed)
    payload["disclaimer"] = DISCLAIMER
    return payload


@router.post(
    "/image/path",
    response_model=AnalysisResponse,
    summary="Analyse one image stored on the server",
    description=(
        "Run the complete pipeline on an image path: load, optional rotation, "
        "grayscale/blur, Otsu threshold, Sobel/Prewitt/Canny, metrics, neural "
        "classification and optional stage-image export."
    ),
    responses={404: {"description": "Image or output directory not found"},
               422: {"description": "Invalid extension or image content"}},
)
def analyze_image_path(request: PathAnalysisRequest) -> AnalysisResponse:
    _validate_extension(request.path)
    out_dir = _resolve_out_dir(request.out_dir)
    with runtime.get_lock():
        model = runtime.get_model_params()
        detailed = analysis_service.analyze_path(
            request.path, model, runtime.get_store(), out_dir=out_dir,
            rotate=request.rotate, canny_preset=request.canny_preset,
            save=request.save, verbose=False, return_details=True,
        )
    return AnalysisResponse(**_analysis_response(detailed))


@router.post(
    "/image/upload",
    response_model=AnalysisResponse,
    summary="Upload and analyse one image",
    description=(
        "Multipart equivalent of `/analysis/image/path`, intended for browser "
        "clients. The uploaded bytes are decoded in memory with OpenCV."
    ),
    responses={400: {"description": "Empty upload"},
               422: {"description": "Unsupported extension or undecodable image"}},
)
def analyze_image_upload(
    file: UploadFile = File(..., description="Image file (.jpg/.jpeg/.png/.bmp)."),
    rotate: float = Form(0.0, ge=-360.0, le=360.0),
    canny_preset: CannyPreset = Form("medium"),
    save: bool = Form(True),
    out_dir: Optional[str] = Form(None),
) -> AnalysisResponse:
    _validate_extension(file.filename or "")
    data = file.file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    with runtime.get_lock():
        model = runtime.get_model_params()
        detailed = analysis_service.analyze_uploaded_bytes(
            data, file.filename or "upload.png", model, runtime.get_store(),
            out_dir=_resolve_out_dir(out_dir), rotate=rotate,
            canny_preset=canny_preset, save=save, verbose=False,
        )
    return AnalysisResponse(**_analysis_response(detailed))


@router.post(
    "/batch",
    response_model=BatchAnalysisResponse,
    summary="Analyse every image in a folder",
    description=(
        "Analyse all supported images in a folder, store them under one batch, "
        "skip undecodable files and report accuracy on filenames containing "
        "`_clear_` / `_flag_` ground truth."
    ),
    responses={404: {"description": "Folder not found"}},
)
def analyze_folder(request: BatchAnalysisRequest) -> BatchAnalysisResponse:
    out_dir = _resolve_out_dir(request.out_dir)
    with runtime.get_lock():
        model = runtime.get_model_params()
        detailed = analysis_service.analyze_folder_detailed(
            request.folder, model, runtime.get_store(), out_dir=out_dir,
            show=False, save=request.save)
        records = [_analysis_response(item) for item in detailed["details"]]
    accuracy = detailed["accuracy"]
    return BatchAnalysisResponse(
        folder=request.folder,
        batch_id=detailed["batch_id"],
        total_images=detailed["total_images"],
        analyzed=len(detailed["records"]),
        skipped=[SkippedImage(**item) for item in detailed["skipped"]],
        accuracy=SampleAccuracy(**accuracy),
        records=[AnalysisResponse(**item) for item in records],
        disclaimer=DISCLAIMER,
    )

