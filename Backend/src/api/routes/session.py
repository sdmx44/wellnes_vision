"""Session endpoints: records, aggregates, charts and JSON/CSV exports."""
from __future__ import annotations

import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from ... import visualizer
from ...services import runtime
from ...services.config import OUT_DIR
from ..schemas.common import AnalysisRecord
from ..schemas.session import (
    BatchInfo,
    BatchesResponse,
    ChartsRequest,
    ChartsResponse,
    ExportRequest,
    ExportResponse,
    ImagesResponse,
    RecordsResponse,
    SessionResetResponse,
    SessionSummaryResponse,
    TagsResponse,
)
from ..serializers import serialize_record

router = APIRouter(prefix="/session", tags=["Session"])


@router.get(
    "/summary",
    response_model=SessionSummaryResponse,
    summary="Aggregate statistics for the current session",
    description=(
        "Counts clear / re-check / re-capture captures, the mean re-check "
        "probability, tag frequencies, unique images and batch count."
    ),
)
def session_summary() -> SessionSummaryResponse:
    with runtime.get_lock():
        summary = runtime.get_store().summary()
    return SessionSummaryResponse(**summary)


@router.get(
    "/records",
    response_model=RecordsResponse,
    summary="List analysed captures",
    description=(
        "Return session records in chronological order. Filter by tag, by the "
        "stored neural label (`flagged`) or re-capture flag, and keep only the "
        "most recent `limit` entries."
    ),
)
def list_records(
    tag: Optional[str] = Query(None, description="Only records containing this tag."),
    flagged: Optional[bool] = Query(
        None, description="True keeps records whose stored label is 1."),
    recapture: Optional[bool] = Query(
        None, description="True keeps re-capture records, False excludes them."),
    limit: Optional[int] = Query(None, ge=1, le=10000,
                                 description="Keep only the latest N matches."),
) -> RecordsResponse:
    with runtime.get_lock():
        records = list(runtime.get_store().records)
    if tag is not None:
        records = [record for record in records if tag in record["tags"]]
    if flagged is not None:
        records = [record for record in records
                   if (record["result"]["label"] == 1) is flagged]
    if recapture is not None:
        records = [record for record in records
                   if bool(record["result"].get("recapture", False)) is recapture]
    if limit is not None:
        records = records[-limit:]
    return RecordsResponse(
        total=len(records),
        records=[AnalysisRecord(**serialize_record(record)) for record in records],
    )


@router.get(
    "/records/{record_id}",
    response_model=AnalysisRecord,
    summary="Get one capture by id",
    responses={404: {"description": "Record not found"}},
)
def get_record(record_id: int) -> AnalysisRecord:
    with runtime.get_lock():
        for record in runtime.get_store().records:
            if record["id"] == record_id:
                return AnalysisRecord(**serialize_record(record))
    raise HTTPException(status_code=404, detail=f"Record {record_id} was not found.")


@router.get(
    "/tags",
    response_model=TagsResponse,
    summary="List every wellness tag seen in the session",
)
def list_tags() -> TagsResponse:
    with runtime.get_lock():
        tags = sorted(runtime.get_store().unique_tags())
    return TagsResponse(count=len(tags), tags=tags)


@router.get(
    "/images",
    response_model=ImagesResponse,
    summary="List unique image names analysed in the session",
)
def list_images() -> ImagesResponse:
    with runtime.get_lock():
        images = sorted(runtime.get_store().unique_images())
    return ImagesResponse(count=len(images), images=images)


@router.get(
    "/batches",
    response_model=BatchesResponse,
    summary="List folder batches opened in the session",
)
def list_batches() -> BatchesResponse:
    with runtime.get_lock():
        batches = [BatchInfo(**batch) for batch in runtime.get_store().batches]
    return BatchesResponse(count=len(batches), batches=batches)


def _export_json(path: str) -> ExportResponse:
    with runtime.get_lock():
        store = runtime.get_store()
        store.save_json(path)
        count = len(store.records)
    return ExportResponse(format="json", path=path, record_count=count)


def _export_csv(path: str) -> ExportResponse:
    with runtime.get_lock():
        store = runtime.get_store()
        store.export_csv(path)
        count = len(store.records)
    return ExportResponse(format="csv", path=path, record_count=count)


@router.post(
    "/export/json",
    response_model=ExportResponse,
    summary="Write the session log as JSON",
)
def export_json(request: ExportRequest) -> ExportResponse:
    path = request.path or os.path.join(str(OUT_DIR), "session_log.json")
    return _export_json(path)


@router.post(
    "/export/csv",
    response_model=ExportResponse,
    summary="Write the session log as CSV",
)
def export_csv(request: ExportRequest) -> ExportResponse:
    path = request.path or os.path.join(str(OUT_DIR), "session_log.csv")
    return _export_csv(path)


@router.get(
    "/export/json",
    summary="Download the current session log as JSON",
    response_class=FileResponse,
)
def download_json() -> FileResponse:
    path = os.path.join(str(OUT_DIR), "session_log.json")
    _export_json(path)
    return FileResponse(path, media_type="application/json",
                        filename="session_log.json")


@router.get(
    "/export/csv",
    summary="Download the current session log as CSV",
    response_class=FileResponse,
)
def download_csv() -> FileResponse:
    path = os.path.join(str(OUT_DIR), "session_log.csv")
    _export_csv(path)
    return FileResponse(path, media_type="text/csv", filename="session_log.csv")


@router.post(
    "/charts",
    response_model=ChartsResponse,
    summary="Generate the session charts",
    description=(
        "Write `metrics_by_image.png` and `session_trend.png` from the current "
        "records, mirroring the CLI's finish-session step."
    ),
)
def generate_charts(request: ChartsRequest) -> ChartsResponse:
    out_dir = request.out_dir or str(OUT_DIR)
    with runtime.get_lock():
        records = list(runtime.get_store().records)
    paths = visualizer.save_session_charts(records, out_dir, show=False)
    return ChartsResponse(paths=[str(path) for path in paths])


@router.delete(
    "/",
    response_model=SessionResetResponse,
    summary="Start a fresh session",
    description=(
        "Clear the in-memory record/batch history and start a new timestamped "
        "session, exactly like relaunching the original CLI."
    ),
)
def reset_session() -> SessionResetResponse:
    with runtime.get_lock():
        store = runtime.reset_session()
        started_at = store.started_at
    return SessionResetResponse(message="Session cleared.", started_at=started_at)
