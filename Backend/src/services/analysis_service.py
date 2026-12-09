"""Original WellnessVision workflows, extracted from the interactive CLI.

The functions here keep the exact behaviour of the former ``main.py`` helpers:
load -> (rotate) -> analyse -> classify -> log -> save images/figures.  The API
and the optional command-line interface both call this module, so the business
logic exists in one place only.
"""
from __future__ import annotations

import os
from typing import Iterable, List, Optional, Tuple

import cv2
import numpy as np

from .. import visualizer
from ..analytics_storage import SessionStore
from ..neural_classifier import (
    FEATURE_NAMES,
    FEATURE_SCALES,
    LABELS,
    RECAPTURE_LABEL,
    classify_metrics,
    get_model,
    save_model,
    train_default_model,
)
from ..preprocessing import load_and_inspect, rotate_image
from ..sample_generator import write_sample_images
from ..segmentation_edges import CANNY_PRESETS, analyze_image
from .config import DISCLAIMER, IMAGE_EXTENSIONS, MODEL_PATH, OUT_DIR, RAW_DIR

# Expose the most commonly used constants next to the workflows.
__all__ = [
    "DISCLAIMER", "IMAGE_EXTENSIONS", "MODEL_PATH", "OUT_DIR", "RAW_DIR",
    "annotate", "save_outputs", "analyze_array", "analyze_path",
    "analyze_uploaded_bytes", "list_images", "analyze_folder_detailed",
    "analyze_folder", "evaluate_on_samples", "finish_session",
    "ensure_samples", "load_model", "retrain_model", "model_metadata",
    "generate_samples",
]


def annotate(analysis: dict, result: dict) -> "cv2.typing.MatLike":
    """Draw the detected outline and verdict on a copy of the original."""
    canvas = analysis["original"].copy()
    colour = (15, 72, 217) if result["label"] == 1 else (219, 111, 42)   # BGR
    if analysis["contour"] is not None:
        cv2.drawContours(canvas, [analysis["contour"]], -1, colour, 2)
    text = f"{'RE-CHECK' if result['label'] else 'CLEAR'}  p={result['probability']:.2f}"
    cv2.rectangle(canvas, (0, 0), (canvas.shape[1], 28), (255, 255, 255), -1)
    cv2.putText(canvas, text, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2, cv2.LINE_AA)
    return canvas


def save_outputs(stem: str, analysis: dict, annotated, out_dir: str) -> List[str]:
    """Write the processed stages with ``cv2.imwrite`` and return the paths."""
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for suffix, image in (("gray", analysis["gray"]), ("blur", analysis["blurred"]),
                          ("binary", analysis["binary"]), ("sobel", analysis["sobel"]),
                          ("prewitt", analysis["prewitt"]), ("canny", analysis["canny"]),
                          ("annotated", annotated)):
        path = os.path.join(out_dir, f"{stem}_{suffix}.png")
        cv2.imwrite(path, image)
        paths.append(path)
    return paths


def analyze_array(img: np.ndarray, image_name: str, model, store: SessionStore,
                  dimensions: Optional[Tuple[int, int]] = None,
                  out_dir: str = str(OUT_DIR), rotate: float = 0.0,
                  canny_preset: str = "medium", show: bool = False,
                  save: bool = True, batch_id: Optional[int] = None,
                  verbose: bool = True, extra_tags: Optional[Iterable[str]] = None) -> dict:
    """Analyse an in-memory BGR image and return the full result.

    This is the shared implementation behind the path endpoint and the upload
    endpoint.  The returned dictionary contains the stored ``record``, the
    intermediate ``analysis`` stages, the ``result`` and the written files.
    """
    if dimensions is None:
        height, width = img.shape[:2]
        dimensions = (int(width), int(height))

    if rotate:
        img = rotate_image(img, float(rotate))

    analysis = analyze_image(img, canny_preset=canny_preset)
    result = classify_metrics(model, analysis["metrics"])
    record = store.add_record(
        image_name, tuple(dimensions), analysis["canny_pair"],
        analysis["metrics"], result, batch_id=batch_id, extra_tags=extra_tags,
    )

    stem = os.path.splitext(os.path.basename(image_name))[0]
    output_files: List[str] = []
    if save:
        annotated = annotate(analysis, result)
        output_files = save_outputs(stem, analysis, annotated, str(out_dir))
        grid_path = os.path.join(str(out_dir), f"{stem}_grid.png")
        visualizer.plot_processing_grid(
            analysis,
            title=f"{stem} -> {result['label_name']} (p={result['probability']:.2f})",
            save_path=grid_path,
            show=show,
        )
        output_files.append(grid_path)
    elif show:
        visualizer.plot_processing_grid(analysis, title=stem, show=True)

    if verbose:
        m = record["metrics"]
        print(f"  -> {result['label_name']}  (p={result['probability']:.3f})\n"
              f"     foreground {m['foreground_ratio']:.1%} | edge density {m['edge_density']:.2%} | "
              f"asymmetry {m['asymmetry']:.3f} | border roughness {m['border_irregularity']:.2f}\n"
              f"     tags: {', '.join(sorted(record['tags']))}")

    return {
        "record": record,
        "analysis": analysis,
        "result": result,
        "output_files": output_files,
        "image_name": image_name,
    }


def analyze_path(path: str, model, store: SessionStore, out_dir: str = str(OUT_DIR),
                 rotate: float = 0.0, canny_preset: str = "medium", show: bool = False,
                 save: bool = True, batch_id: Optional[int] = None,
                 verbose: bool = True, return_details: bool = False) -> dict:
    """Load -> (rotate) -> analyse -> classify -> log -> save.

    Returns the stored record by default, or the full detailed result when
    ``return_details`` is true (used by the API).
    """
    img, (dims, _channels, _dtype) = load_and_inspect(path, verbose=verbose)
    detailed = analyze_array(
        img, os.path.basename(path), model, store, dimensions=dims,
        out_dir=out_dir, rotate=rotate, canny_preset=canny_preset, show=show,
        save=save, batch_id=batch_id, verbose=verbose,
    )
    return detailed if return_details else detailed["record"]


def analyze_uploaded_bytes(data: bytes, filename: str, model, store: SessionStore,
                           out_dir: str = str(OUT_DIR), rotate: float = 0.0,
                           canny_preset: str = "medium", save: bool = True,
                           verbose: bool = True) -> dict:
    """Decode an uploaded file and run the same analysis as ``analyze_path``."""
    if not data:
        raise ValueError("Uploaded image is empty.")
    buffer = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if img is None or img.size == 0:
        raise ValueError(f"File could not be decoded as an image: {filename}")
    return analyze_array(
        img, os.path.basename(filename) or "upload.png", model, store,
        out_dir=out_dir, rotate=rotate, canny_preset=canny_preset,
        save=save, verbose=verbose,
    )


def list_images(folder: str) -> List[str]:
    """Return the supported image paths in ``folder`` (sorted)."""
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Folder not found: {folder}")
    names = sorted(n for n in os.listdir(folder)
                   if os.path.splitext(n)[1].lower() in IMAGE_EXTENSIONS)
    return [os.path.join(folder, n) for n in names]


def analyze_folder_detailed(folder: str, model, store: SessionStore,
                            out_dir: str = str(OUT_DIR), show: bool = False,
                            save: bool = True) -> dict:
    """Analyse a folder and include skipped files, batch id and sample accuracy."""
    paths = list_images(folder)
    if not paths:
        print(f"No images (.jpg/.png/.bmp) found in {folder}")
        return {
            "records": [],
            "details": [],
            "skipped": [],
            "batch_id": None,
            "total_images": 0,
            "accuracy": {"correct": 0, "total": 0, "accuracy": 0.0},
        }

    batch_id = store.begin_batch(f"folder:{folder}")
    records: List[dict] = []
    details: List[dict] = []
    skipped: List[dict] = []
    for index, path in enumerate(paths, start=1):
        print(f"[{index}/{len(paths)}] {os.path.basename(path)}")
        try:
            detailed = analyze_path(path, model, store, out_dir, show=show,
                                    save=save, batch_id=batch_id, verbose=True,
                                    return_details=True)
            details.append(detailed)
            records.append(detailed["record"])
        except (FileNotFoundError, ValueError) as err:
            print(f"  ! skipped: {err}")
            skipped.append({"image": os.path.basename(path), "error": str(err)})

    accuracy = evaluate_on_samples(records)
    return {
        "records": records,
        "details": details,
        "skipped": skipped,
        "batch_id": batch_id,
        "total_images": len(paths),
        "accuracy": accuracy,
    }


def analyze_folder(folder: str, model, store: SessionStore, out_dir: str = str(OUT_DIR),
                   show: bool = False, save: bool = True) -> List[dict]:
    """Backwards-compatible wrapper returning only the stored records."""
    return analyze_folder_detailed(folder, model, store, out_dir, show, save)["records"]


def evaluate_on_samples(records: List[dict]) -> dict:
    """Compare predictions with the ground truth encoded in sample filenames."""
    correct = total = 0
    for record in records:
        name = record["image"]
        if "_flag_" in name:
            truth = 1
        elif "_clear_" in name:
            truth = 0
        else:
            continue
        total += 1
        correct += int(record["result"]["label"] == truth)
    accuracy = (correct / total) if total else 0.0
    if total:
        print(f"Accuracy on labelled sample images: {correct}/{total} = {accuracy:.0%}")
    return {"correct": correct, "total": total, "accuracy": accuracy}


def finish_session(store: SessionStore, out_dir: str = str(OUT_DIR), show: bool = False) -> dict:
    """Print the summary and write JSON, CSV and charts."""
    summary = store.summary()
    print("\n=== Session summary ===")
    print(f"Captures: {summary['total']}  (clear {summary['clear']}, "
          f"re-check {summary['flagged']}, re-capture {summary['recapture']})")
    print(f"Mean re-check probability: {summary['mean_probability']:.2f}")
    for tag, count in sorted(summary["tag_counts"].items()):
        print(f"  {tag}: {count}")
    if not summary["total"]:
        return summary
    store.save_json(os.path.join(out_dir, "session_log.json"))
    store.export_csv(os.path.join(out_dir, "session_log.csv"))
    visualizer.save_session_charts(store.records, out_dir, show=show)
    print(f"Saved session_log.json/.csv and charts to {out_dir}/")
    print(DISCLAIMER)
    return summary


def ensure_samples() -> None:
    """Create the synthetic demo images when ``data/raw`` has none."""
    if not os.path.isdir(RAW_DIR) or not list_images(str(RAW_DIR)):
        print("No sample images found - generating synthetic ones...")
        write_sample_images(str(RAW_DIR))


def load_model(retrain: bool = False):
    """Load the cached network (or retrain it) and optionally plot the loss."""
    params, report = get_model(str(MODEL_PATH), retrain=retrain)
    if report:
        print(f"[model] trained: train acc {report['train_accuracy']:.1%}, "
              f"validation acc {report['val_accuracy']:.1%}")
        visualizer.plot_training_loss(
            report["losses"], save_path=os.path.join(str(OUT_DIR), "training_loss.png"))
    return params


def retrain_model(n_samples: int = 400, seed: int = 0, epochs: int = 3000,
                  save: bool = True, verbose: bool = False):
    """Train a fresh network on synthetic captures and cache its weights."""
    params, report = train_default_model(
        n_samples=n_samples, seed=seed, epochs=epochs, verbose=verbose)
    visualizer.plot_training_loss(
        report["losses"], save_path=os.path.join(str(OUT_DIR), "training_loss.png"))
    if save:
        save_model(params, str(MODEL_PATH))
    return params, report


def model_metadata() -> dict:
    """Static description of the model and its features."""
    return {
        "architecture": "4 inputs -> 8 ReLU hidden units -> 1 sigmoid output",
        "feature_names": list(FEATURE_NAMES),
        "feature_scales": {name: float(scale) for name, scale in FEATURE_SCALES.items()},
        "labels": {str(key): value for key, value in LABELS.items()},
        "recapture_label": RECAPTURE_LABEL,
        "canny_presets": {name: list(pair) for name, pair in CANNY_PRESETS.items()},
        "disclaimer": DISCLAIMER,
    }


def generate_samples(out_dir: str = str(RAW_DIR), seed: int = 2024) -> List[str]:
    """Write the synthetic sample images and return their paths."""
    return write_sample_images(out_dir, seed=seed)
