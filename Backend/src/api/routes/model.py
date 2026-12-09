"""Neural-network endpoints: status, retraining and metric scoring."""
from __future__ import annotations

from fastapi import APIRouter

from ...analytics_storage import derive_tags
from ...neural_classifier import classify_metrics
from ...services import runtime
from ...services.config import MODEL_PATH
from ..schemas.model import (
    ClassifyMetricsRequest,
    ClassifyMetricsResponse,
    ModelInfoResponse,
    RetrainRequest,
    RetrainResponse,
)

router = APIRouter(prefix="/model", tags=["Model"])


@router.get(
    "/info",
    response_model=ModelInfoResponse,
    summary="Describe the neural network and its feature configuration",
)
def model_info() -> ModelInfoResponse:
    with runtime.get_lock():
        return ModelInfoResponse(**runtime.current_model_report())


@router.post(
    "/retrain",
    response_model=RetrainResponse,
    summary="Retrain the neural network from synthetic captures",
    description=(
        "Rebuild the training set by running the real image pipeline over "
        "synthetic spot/posture captures, train the NumPy network, plot the loss "
        "curve and (optionally) cache the new weights."
    ),
)
def retrain(request: RetrainRequest) -> RetrainResponse:
    with runtime.get_lock():
        _params, report = runtime.retrain_model(
            n_samples=request.n_samples,
            seed=request.seed,
            epochs=request.epochs,
            save=request.save,
            verbose=request.verbose,
        )
    losses = [float(value) for value in report["losses"]]
    return RetrainResponse(
        train_accuracy=float(report["train_accuracy"]),
        val_accuracy=float(report["val_accuracy"]),
        n_train=int(report["n_train"]),
        n_val=int(report["n_val"]),
        final_loss=losses[-1] if losses else 0.0,
        losses=losses,
        saved=request.save,
        model_path=str(MODEL_PATH),
    )


@router.post(
    "/classify",
    response_model=ClassifyMetricsResponse,
    summary="Classify precomputed image metrics",
    description=(
        "Apply the existing quality gate and neural network directly to the four "
        "metric values, without running the image pipeline. Useful for clients "
        "that already have metrics or for what-if exploration."
    ),
)
def classify(request: ClassifyMetricsRequest) -> ClassifyMetricsResponse:
    metrics = request.model_dump()
    with runtime.get_lock():
        params = runtime.get_model_params()
        result = classify_metrics(params, metrics)
    tags = derive_tags(metrics, result)
    return ClassifyMetricsResponse(**result, tags=sorted(tags))
