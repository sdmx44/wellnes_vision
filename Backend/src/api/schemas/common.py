"""Schemas shared by several routers."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class Metrics(BaseModel):
    """The four measurements extracted from an image."""

    foreground_ratio: float = Field(..., ge=0.0, le=1.0,
                                    description="Share of the frame occupied by the subject.")
    edge_density: float = Field(..., ge=0.0, le=1.0,
                                description="Share of pixels that are Canny edges.")
    asymmetry: float = Field(..., ge=0.0, le=1.0,
                             description="Left/right mirror mismatch (0 = symmetric).")
    border_irregularity: float = Field(..., ge=0.0, le=1.0,
                                       description="Outline length / convex-hull length, scaled.")


class ClassificationResult(BaseModel):
    label: int = Field(..., ge=0, le=1,
                       description="0 = clear, 1 = re-check / re-capture.")
    label_name: str
    probability: float = Field(..., ge=0.0, le=1.0)
    recapture: bool


class ProcessingInfo(BaseModel):
    threshold_used: float
    inverted: bool
    canny_pair: List[int]
    output_files: List[str]


class AnalysisRecord(BaseModel):
    id: int
    timestamp: str
    image: str
    dimensions: Tuple[int, int]
    threshold_pair: Tuple[int, int]
    metrics: Metrics
    result: ClassificationResult
    tags: List[str]
    batch_id: Optional[int] = None


class AnalysisResponse(AnalysisRecord):
    processing: ProcessingInfo
    disclaimer: str


class ErrorResponse(BaseModel):
    detail: Any
    error: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class FeatureConfigResponse(BaseModel):
    feature_names: List[str]
    feature_scales: Dict[str, float]
    labels: Dict[str, str]
    recapture_label: str
    canny_presets: Dict[str, List[int]]
    threshold_test_values: List[int]
    image_extensions: List[str]
    disclaimer: str
