"""Service metadata, health and pipeline configuration endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from ...neural_classifier import FEATURE_NAMES, FEATURE_SCALES, LABELS, RECAPTURE_LABEL
from ...segmentation_edges import CANNY_PRESETS, THRESHOLD_TEST_VALUES
from ...services.config import DISCLAIMER, IMAGE_EXTENSIONS
from ..schemas.common import FeatureConfigResponse, HealthResponse

router = APIRouter(tags=["System"])

VERSION = "1.0.0"


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="WellnessVision API", version=VERSION)


@router.get(
    "/config",
    response_model=FeatureConfigResponse,
    summary="Pipeline feature configuration and presets",
    description=(
        "Expose the Canny presets, threshold study values, feature names/scales, "
        "label names, supported extensions and the educational disclaimer."
    ),
)
def config() -> FeatureConfigResponse:
    return FeatureConfigResponse(
        feature_names=list(FEATURE_NAMES),
        feature_scales={name: float(scale) for name, scale in FEATURE_SCALES.items()},
        labels={str(key): value for key, value in LABELS.items()},
        recapture_label=RECAPTURE_LABEL,
        canny_presets={name: list(pair) for name, pair in CANNY_PRESETS.items()},
        threshold_test_values=list(THRESHOLD_TEST_VALUES),
        image_extensions=sorted(IMAGE_EXTENSIONS),
        disclaimer=DISCLAIMER,
    )
