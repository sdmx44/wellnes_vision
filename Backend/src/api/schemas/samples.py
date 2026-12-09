"""Request/response schemas for synthetic sample generation."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class GenerateSamplesRequest(BaseModel):
    out_dir: Optional[str] = Field(
        None, description="Destination directory; defaults to data/raw.")
    seed: int = Field(2024, description="Random seed for reproducible samples.")


class GenerateSamplesResponse(BaseModel):
    out_dir: str
    count: int
    paths: List[str]


class SampleImagesResponse(BaseModel):
    folder: str
    count: int
    images: List[str]
