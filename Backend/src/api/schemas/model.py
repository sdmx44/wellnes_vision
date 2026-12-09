"""Request/response schemas for neural-network endpoints."""
from __future__ import annotations

from typing import Dict, List

from pydantic import BaseModel, Field

from .common import ClassificationResult


class RetrainRequest(BaseModel):
    n_samples: int = Field(400, ge=20, le=10000,
                           description="Synthetic captures used for training.")
    epochs: int = Field(3000, ge=10, le=100000,
                        description="Full-batch gradient-descent epochs.")
    seed: int = Field(0, description="Random seed for reproducible datasets/splits.")
    save: bool = Field(True, description="Persist the new weights to data/processed.")
    verbose: bool = Field(False, description="Print epoch losses while training.")


class RetrainResponse(BaseModel):
    train_accuracy: float = Field(..., ge=0.0, le=1.0)
    val_accuracy: float = Field(..., ge=0.0, le=1.0)
    n_train: int
    n_val: int
    final_loss: float
    losses: List[float]
    saved: bool
    model_path: str


class ClassifyMetricsRequest(BaseModel):
    foreground_ratio: float = Field(..., ge=0.0, le=1.0)
    edge_density: float = Field(..., ge=0.0, le=1.0)
    asymmetry: float = Field(..., ge=0.0, le=1.0)
    border_irregularity: float = Field(..., ge=0.0, le=1.0)


class ClassifyMetricsResponse(ClassificationResult):
    tags: List[str]


class ModelParameters(BaseModel):
    n_features: int
    n_hidden: int
    n_outputs: int


class ModelInfoResponse(BaseModel):
    architecture: str
    feature_names: List[str]
    feature_scales: Dict[str, float]
    labels: Dict[str, str]
    recapture_label: str
    canny_presets: Dict[str, List[int]]
    disclaimer: str
    model_path: str
    model_file_exists: bool
    model_loaded: bool
    parameters: ModelParameters
