"""Synthetic sample-image endpoints."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query

from ...services import analysis_service
from ...services.config import RAW_DIR
from ..schemas.samples import (
    GenerateSamplesRequest,
    GenerateSamplesResponse,
    SampleImagesResponse,
)

router = APIRouter(prefix="/samples", tags=["Samples"])


@router.post(
    "/generate",
    response_model=GenerateSamplesResponse,
    summary="Generate the synthetic demo images",
    description=(
        "Draw the balanced spot/posture demo captures (plus the 12-degree "
        "camera-tilt photo) with known ground truth encoded in their names."
    ),
)
def generate_samples(request: GenerateSamplesRequest) -> GenerateSamplesResponse:
    out_dir = request.out_dir or str(RAW_DIR)
    paths = analysis_service.generate_samples(out_dir, seed=request.seed)
    return GenerateSamplesResponse(
        out_dir=out_dir, count=len(paths), paths=[str(path) for path in paths])


@router.get(
    "/images",
    response_model=SampleImagesResponse,
    summary="List the images available in a folder",
    responses={404: {"description": "Folder not found"}},
)
def list_sample_images(
    folder: Optional[str] = Query(
        None, description="Folder to inspect; defaults to data/raw."),
) -> SampleImagesResponse:
    target = folder or str(RAW_DIR)
    images = analysis_service.list_images(target)
    return SampleImagesResponse(folder=target, count=len(images), images=images)
