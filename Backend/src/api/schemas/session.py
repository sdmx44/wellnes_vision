"""Request/response schemas for session reporting and exports."""
from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from .common import AnalysisRecord


class SessionSummaryResponse(BaseModel):
    total: int
    clear: int
    flagged: int
    recapture: int
    mean_probability: float
    tag_counts: Dict[str, int]
    unique_images: int
    batches: int


class RecordsResponse(BaseModel):
    total: int
    records: List[AnalysisRecord]


class TagsResponse(BaseModel):
    count: int
    tags: List[str]


class ImagesResponse(BaseModel):
    count: int
    images: List[str]


class BatchInfo(BaseModel):
    batch_id: int
    label: str
    record_ids: List[int]


class BatchesResponse(BaseModel):
    count: int
    batches: List[BatchInfo]


class ExportRequest(BaseModel):
    path: Optional[str] = Field(
        None, description="Destination file; defaults to data/processed/session_log.*")


class ExportResponse(BaseModel):
    format: str
    path: str
    record_count: int


class ChartsRequest(BaseModel):
    out_dir: Optional[str] = Field(
        None, description="Directory for the PNG charts; defaults to data/processed.")


class ChartsResponse(BaseModel):
    paths: List[str]


class SessionResetResponse(BaseModel):
    message: str
    started_at: str
