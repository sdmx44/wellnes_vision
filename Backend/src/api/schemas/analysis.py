"""Request/response schemas for image analysis endpoints."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from .common import AnalysisResponse

CannyPreset = Literal["low", "medium", "high"]


class PathAnalysisRequest(BaseModel):
    path: str = Field(..., min_length=1,
                      description="Path to a .jpg/.jpeg/.png/.bmp image.")
    rotate: float = Field(0.0, ge=-360.0, le=360.0,
                          description="Degrees to rotate before analysis (+ = counter-clockwise).")
    canny_preset: CannyPreset = Field("medium", description="Canny threshold preset.")
    save: bool = Field(True, description="Write stage images and the processing grid.")
    out_dir: Optional[str] = Field(
        None, description="Output directory; defaults to data/processed.")


class BatchAnalysisRequest(BaseModel):
    folder: str = Field(..., min_length=1, description="Folder containing images.")
    out_dir: Optional[str] = Field(
        None, description="Output directory; defaults to data/processed.")
    save: bool = Field(True, description="Write stage images and processing grids.")


class SkippedImage(BaseModel):
    image: str
    error: str


class SampleAccuracy(BaseModel):
    correct: int
    total: int
    accuracy: float = Field(..., ge=0.0, le=1.0)


class BatchAnalysisResponse(BaseModel):
    folder: str
    batch_id: Optional[int]
    total_images: int
    analyzed: int
    skipped: List[SkippedImage]
    accuracy: SampleAccuracy
    records: List[AnalysisResponse]
    disclaimer: str
