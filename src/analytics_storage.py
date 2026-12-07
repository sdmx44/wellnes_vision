"""Session tracking for WellnessVision (Member 3).

Deliberately built from the core Python data structures taught in the course:

* **dict**  - one nested dictionary per analysed capture
* **list**  - the chronological history of records and of batches
* **tuple** - immutable image dimensions and (low, high) threshold pairs
* **set**   - unique wellness tags, with automatic de-duplication
* **loops** - every summary is computed with explicit ``for`` loops
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Set, Tuple

# Tag rules (see derive_tags). Values mirror the feature distributions seen in
# the synthetic training data.
ASYMMETRY_TAG_THRESHOLD = 0.05
BORDER_TAG_THRESHOLD = 0.25
COMPACT_SUBJECT_MAX_RATIO = 0.25   # border roughness only judged on compact lesions
EDGE_DENSITY_TAG_THRESHOLD = 0.02


def derive_tags(metrics: Dict[str, float], result: Dict[str, object]) -> Set[str]:
    """Build the set of wellness tags that describe one capture."""
    tags: Set[str] = set()
    if result.get("recapture"):
        tags.add("needs-recapture")
        return tags
    if metrics["asymmetry"] >= ASYMMETRY_TAG_THRESHOLD:
        tags.add("high-asymmetry")
    if (metrics["border_irregularity"] >= BORDER_TAG_THRESHOLD
            and metrics["foreground_ratio"] <= COMPACT_SUBJECT_MAX_RATIO):
        tags.add("irregular-border")
    if metrics["edge_density"] >= EDGE_DENSITY_TAG_THRESHOLD:
        tags.add("high-edge-density")
    if result.get("label") == 0 and not tags:
        tags.add("clear-framing")
    if result.get("label") == 1 and not tags:
        tags.add("model-flagged")
    return tags


class SessionStore:
    """In-memory log of every analysed image in a session."""

    def __init__(self) -> None:
        self.records: List[dict] = []          # chronological history
        self.batches: List[dict] = []          # one entry per batch run
        self.known_tags: Set[str] = set()      # every tag seen so far (unique)
        self.started_at: str = datetime.now().isoformat(timespec="seconds")

    # -- writing ------------------------------------------------------------
    def begin_batch(self, label: str) -> int:
        """Open a new batch and return its id."""
        batch_id = len(self.batches) + 1
        self.batches.append({"batch_id": batch_id, "label": label, "record_ids": []})
        return batch_id

    def add_record(self, image_name: str, dimensions: Tuple[int, int],
                   threshold_pair: Tuple[int, int], metrics: Dict[str, float],
                   result: Dict[str, object], batch_id: Optional[int] = None,
                   extra_tags: Optional[Iterable[str]] = None) -> dict:
        """Store one capture as a nested dictionary and return it."""
        tags = derive_tags(metrics, result)
        if extra_tags:
            tags.update(extra_tags)            # set.update de-duplicates for free
        record = {
            "id": len(self.records) + 1,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "image": image_name,
            "dimensions": tuple(dimensions),            # (width, height)
            "threshold_pair": tuple(threshold_pair),    # Canny (low, high)
            "metrics": {k: float(v) for k, v in metrics.items()},
            "result": {
                "label": int(result["label"]),
                "label_name": str(result["label_name"]),
                "probability": float(result["probability"]),
                "recapture": bool(result.get("recapture", False)),
            },
            "tags": tags,
            "batch_id": batch_id,
        }
        self.records.append(record)
        self.known_tags |= tags
        if batch_id is not None:
            for batch in self.batches:
                if batch["batch_id"] == batch_id:
                    batch["record_ids"].append(record["id"])
        return record

    # -- querying -----------------------------------------------------------
    def flagged(self) -> List[dict]:
        return [r for r in self.records if r["result"]["label"] == 1]

    def by_tag(self, tag: str) -> List[dict]:
        return [r for r in self.records if tag in r["tags"]]

    def unique_images(self) -> Set[str]:
        return {r["image"] for r in self.records}

    def unique_tags(self) -> Set[str]:
        return set(self.known_tags)

    def latest(self, n: int = 5) -> List[dict]:
        return self.records[-n:]

    def summary(self) -> Dict[str, object]:
        """Aggregate statistics computed with explicit loops."""
        total = flagged = recapture = 0
        prob_sum = 0.0
        tag_counts: Dict[str, int] = {}
        for record in self.records:
            total += 1
            prob_sum += record["result"]["probability"]
            if record["result"]["recapture"]:
                recapture += 1
            elif record["result"]["label"] == 1:
                flagged += 1
            for tag in record["tags"]:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return {
            "total": total,
            "clear": total - flagged - recapture,
            "flagged": flagged,
            "recapture": recapture,
            "mean_probability": prob_sum / total if total else 0.0,
            "tag_counts": tag_counts,
            "unique_images": len(self.unique_images()),
            "batches": len(self.batches),
        }

    # -- persistence --------------------------------------------------------
    def to_jsonable(self) -> dict:
        """Tuples -> lists and sets -> sorted lists so ``json`` can store them."""
        records = []
        for record in self.records:
            item = dict(record)
            item["dimensions"] = list(record["dimensions"])
            item["threshold_pair"] = list(record["threshold_pair"])
            item["tags"] = sorted(record["tags"])
            records.append(item)
        return {"started_at": self.started_at, "batches": self.batches, "records": records}

    def save_json(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.to_jsonable(), handle, indent=2)

    @classmethod
    def load_json(cls, path: str) -> "SessionStore":
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        store = cls()
        store.started_at = data.get("started_at", store.started_at)
        store.batches = data.get("batches", [])
        for item in data.get("records", []):
            item["dimensions"] = tuple(item["dimensions"])
            item["threshold_pair"] = tuple(item["threshold_pair"])
            item["tags"] = set(item["tags"])
            store.records.append(item)
            store.known_tags |= item["tags"]
        return store

    def export_csv(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        header = ["id", "image", "width", "height", "foreground_ratio", "edge_density",
                  "asymmetry", "border_irregularity", "probability", "label_name", "tags"]
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            for r in self.records:
                m = r["metrics"]
                writer.writerow([
                    r["id"], r["image"], r["dimensions"][0], r["dimensions"][1],
                    round(m["foreground_ratio"], 4), round(m["edge_density"], 4),
                    round(m["asymmetry"], 4), round(m["border_irregularity"], 4),
                    round(r["result"]["probability"], 4), r["result"]["label_name"],
                    ";".join(sorted(r["tags"])),
                ])
