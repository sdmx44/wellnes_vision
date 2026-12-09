"""Helpers that turn internal session records into JSON-safe structures."""
from __future__ import annotations

from typing import Any, Dict


def serialize_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a ``SessionStore`` record (tuples/sets included) to plain JSON."""
    return {
        "id": int(record["id"]),
        "timestamp": str(record["timestamp"]),
        "image": str(record["image"]),
        "dimensions": [int(record["dimensions"][0]), int(record["dimensions"][1])],
        "threshold_pair": [int(record["threshold_pair"][0]),
                           int(record["threshold_pair"][1])],
        "metrics": {key: float(value) for key, value in record["metrics"].items()},
        "result": {
            "label": int(record["result"]["label"]),
            "label_name": str(record["result"]["label_name"]),
            "probability": float(record["result"]["probability"]),
            "recapture": bool(record["result"].get("recapture", False)),
        },
        "tags": sorted(str(tag) for tag in record["tags"]),
        "batch_id": record.get("batch_id"),
    }


def serialize_analysis(detailed: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten a detailed analysis result for an API response."""
    analysis = detailed["analysis"]
    record = serialize_record(detailed["record"])
    record["processing"] = {
        "threshold_used": float(analysis["threshold_used"]),
        "inverted": bool(analysis["inverted"]),
        "canny_pair": [int(analysis["canny_pair"][0]), int(analysis["canny_pair"][1])],
        "output_files": [str(path) for path in detailed.get("output_files", [])],
    }
    return record
