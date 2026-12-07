"""WellnessVision - visual wellness & posture / skin-boundary analyzer.

Run ``python main.py`` for the interactive menu, or use flags, e.g.::

    python main.py --image data/raw/spot_flag_01.png
    python main.py --batch data/raw --no-show
    python main.py --image data/raw/posture_camera_tilt_12deg.png --rotate -12
    python main.py --webcam

This tool is an educational computer-vision demo. It is NOT a medical device
and never diagnoses anything: a "re-check" flag only means a capture looks
lopsided or ragged and is worth a second look (or a professional opinion).
"""
from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

import cv2

from src import visualizer
from src.analytics_storage import SessionStore
from src.neural_classifier import classify_metrics, get_model, DEFAULT_MODEL_PATH
from src.preprocessing import load_and_inspect, rotate_image
from src.sample_generator import write_sample_images
from src.segmentation_edges import CANNY_PRESETS, analyze_image
from src.webcam_realtime import run_webcam

RAW_DIR = os.path.join("data", "raw")
OUT_DIR = os.path.join("data", "processed")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}   # a set: fast membership test
DISCLAIMER = ("Educational demo - not a medical device. A re-check flag is not a "
              "diagnosis; consult a professional about any health concern.")


# --------------------------------------------------------------------------- #
# Core workflow
# --------------------------------------------------------------------------- #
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
    """Write the processed stages with cv2.imwrite and return the paths."""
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


def analyze_path(path: str, model, store: SessionStore, out_dir: str = OUT_DIR,
                 rotate: float = 0.0, canny_preset: str = "medium", show: bool = False,
                 save: bool = True, batch_id: Optional[int] = None,
                 verbose: bool = True) -> dict:
    """Load -> (rotate) -> analyse -> classify -> log -> save. Returns the record."""
    img, (dims, channels, dtype) = load_and_inspect(path, verbose=verbose)
    if rotate:
        img = rotate_image(img, rotate)

    analysis = analyze_image(img, canny_preset=canny_preset)
    result = classify_metrics(model, analysis["metrics"])
    record = store.add_record(os.path.basename(path), dims, analysis["canny_pair"],
                              analysis["metrics"], result, batch_id=batch_id)

    stem = os.path.splitext(os.path.basename(path))[0]
    if save:
        save_outputs(stem, analysis, annotate(analysis, result), out_dir)
        visualizer.plot_processing_grid(
            analysis, title=f"{stem} -> {result['label_name']} (p={result['probability']:.2f})",
            save_path=os.path.join(out_dir, f"{stem}_grid.png"), show=show)
    elif show:
        visualizer.plot_processing_grid(analysis, title=stem, show=True)

    if verbose:
        m = record["metrics"]
        print(f"  -> {result['label_name']}  (p={result['probability']:.3f})\n"
              f"     foreground {m['foreground_ratio']:.1%} | edge density {m['edge_density']:.2%} | "
              f"asymmetry {m['asymmetry']:.3f} | border roughness {m['border_irregularity']:.2f}\n"
              f"     tags: {', '.join(sorted(record['tags']))}")
    return record


def list_images(folder: str) -> List[str]:
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Folder not found: {folder}")
    names = sorted(n for n in os.listdir(folder)
                   if os.path.splitext(n)[1].lower() in IMAGE_EXTENSIONS)
    return [os.path.join(folder, n) for n in names]


def analyze_folder(folder: str, model, store: SessionStore, out_dir: str = OUT_DIR,
                   show: bool = False) -> List[dict]:
    paths = list_images(folder)
    if not paths:
        print(f"No images (.jpg/.png/.bmp) found in {folder}")
        return []
    batch_id = store.begin_batch(f"folder:{folder}")
    records = []
    for index, path in enumerate(paths, start=1):
        print(f"[{index}/{len(paths)}] {os.path.basename(path)}")
        try:
            records.append(analyze_path(path, model, store, out_dir, show=show,
                                        batch_id=batch_id, verbose=True))
        except (FileNotFoundError, ValueError) as err:
            print(f"  ! skipped: {err}")
    return records


def evaluate_on_samples(records: List[dict]) -> None:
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
    if total:
        print(f"Accuracy on labelled sample images: {correct}/{total} = {correct / total:.0%}")


def finish_session(store: SessionStore, out_dir: str = OUT_DIR, show: bool = False) -> None:
    """Print the summary and write JSON, CSV and charts."""
    summary = store.summary()
    print("\n=== Session summary ===")
    print(f"Captures: {summary['total']}  (clear {summary['clear']}, "
          f"re-check {summary['flagged']}, re-capture {summary['recapture']})")
    print(f"Mean re-check probability: {summary['mean_probability']:.2f}")
    for tag, count in sorted(summary["tag_counts"].items()):
        print(f"  {tag}: {count}")
    if not summary["total"]:
        return
    store.save_json(os.path.join(out_dir, "session_log.json"))
    store.export_csv(os.path.join(out_dir, "session_log.csv"))
    visualizer.save_session_charts(store.records, out_dir, show=show)
    print(f"Saved session_log.json/.csv and charts to {out_dir}/")
    print(DISCLAIMER)


def ensure_samples() -> None:
    if not os.path.isdir(RAW_DIR) or not list_images(RAW_DIR):
        print("No sample images found - generating synthetic ones...")
        write_sample_images(RAW_DIR)


def load_model(retrain: bool = False):
    params, report = get_model(DEFAULT_MODEL_PATH, retrain=retrain)
    if report:
        print(f"[model] trained: train acc {report['train_accuracy']:.1%}, "
              f"validation acc {report['val_accuracy']:.1%}")
        visualizer.plot_training_loss(report["losses"],
                                      save_path=os.path.join(OUT_DIR, "training_loss.png"))
    return params


# --------------------------------------------------------------------------- #
# Interactive menu
# --------------------------------------------------------------------------- #
MENU = """
==============  WellnessVision  ==============
 1) Single image analysis
 2) Batch folder analysis
 3) Live webcam mode (press q to quit)
 4) Retrain the neural network
 5) Session summary, charts & export
 6) Generate sample images
 0) Exit
"""


def ask(prompt: str, default: str = "") -> str:
    reply = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
    return reply or default


def menu(show: bool = True) -> None:
    model = load_model()
    store = SessionStore()
    print(DISCLAIMER)

    while True:
        print(MENU)
        choice = ask("Choose an option", "1")

        if choice == "1":
            path = ask("Image path", os.path.join(RAW_DIR, "spot_flag_01.png"))
            try:
                angle = float(ask("Rotation to correct tilt, degrees (+ = counter-clockwise)", "0"))
            except ValueError:
                print("Not a number - using 0.")
                angle = 0.0
            preset = ask(f"Canny preset {sorted(CANNY_PRESETS)}", "medium")
            if preset not in CANNY_PRESETS:
                print("Unknown preset - using medium.")
                preset = "medium"
            try:
                analyze_path(path, model, store, rotate=angle, canny_preset=preset, show=show)
            except (FileNotFoundError, ValueError) as err:
                print(f"Error: {err}")
        elif choice == "2":
            folder = ask("Folder", RAW_DIR)
            try:
                records = analyze_folder(folder, model, store, show=False)
                evaluate_on_samples(records)
            except FileNotFoundError as err:
                print(f"Error: {err}")
        elif choice == "3":
            run_webcam()
        elif choice == "4":
            model = load_model(retrain=True)
        elif choice == "5":
            finish_session(store, show=show)
        elif choice == "6":
            paths = write_sample_images(RAW_DIR)
            print(f"Wrote {len(paths)} sample images to {RAW_DIR}/")
        elif choice == "0":
            if store.records:
                finish_session(store, show=False)
            print("Goodbye!")
            break
        else:
            print("Invalid option, please choose 0-6.")


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="WellnessVision - visual wellness analyzer")
    parser.add_argument("--image", help="analyse a single image")
    parser.add_argument("--batch", metavar="FOLDER", help="analyse every image in a folder")
    parser.add_argument("--webcam", action="store_true", help="start live webcam mode")
    parser.add_argument("--rotate", type=float, default=0.0,
                        help="degrees to rotate before analysis (+ = counter-clockwise)")
    parser.add_argument("--preset", choices=sorted(CANNY_PRESETS), default="medium")
    parser.add_argument("--retrain", action="store_true", help="retrain the neural network")
    parser.add_argument("--no-show", action="store_true", help="save figures without opening windows")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    show = not args.no_show

    if not (args.image or args.batch or args.webcam):
        ensure_samples()
        menu(show=show)
        return 0

    if args.webcam:
        return 0 if run_webcam() else 1

    model = load_model(retrain=args.retrain)
    store = SessionStore()
    try:
        if args.image:
            analyze_path(args.image, model, store, rotate=args.rotate,
                         canny_preset=args.preset, show=show)
        if args.batch:
            records = analyze_folder(args.batch, model, store, show=False)
            evaluate_on_samples(records)
    except (FileNotFoundError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    finish_session(store, show=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
