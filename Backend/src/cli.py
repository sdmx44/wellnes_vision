"""Optional command-line interface for WellnessVision.

The web API replaced ``main.py`` as the application entry point, but the
original interactive/flag-driven workflow is preserved here:

    python -m src.cli
    python -m src.cli --image data/raw/spot_flag_01.png
    python -m src.cli --batch data/raw --no-show
"""
from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from .analytics_storage import SessionStore
from .sample_generator import write_sample_images
from .segmentation_edges import CANNY_PRESETS
from .services import analysis_service
from .services.config import DISCLAIMER, OUT_DIR, RAW_DIR

MENU = """
==============  WellnessVision  ==============
 1) Single image analysis
 2) Batch folder analysis
 3) Retrain the neural network
 4) Session summary, charts & export
 5) Generate sample images
 0) Exit
"""


def ask(prompt: str, default: str = "") -> str:
    reply = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
    return reply or default


def menu(show: bool = True) -> None:
    model = analysis_service.load_model()
    store = SessionStore()
    print(DISCLAIMER)

    while True:
        print(MENU)
        choice = ask("Choose an option", "1")

        if choice == "1":
            path = ask("Image path", os.path.join(str(RAW_DIR), "spot_flag_01.png"))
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
                analysis_service.analyze_path(
                    path, model, store, out_dir=str(OUT_DIR), rotate=angle,
                    canny_preset=preset, show=show)
            except (FileNotFoundError, ValueError) as err:
                print(f"Error: {err}")
        elif choice == "2":
            folder = ask("Folder", str(RAW_DIR))
            try:
                records = analysis_service.analyze_folder(
                    folder, model, store, out_dir=str(OUT_DIR), show=False)
                analysis_service.evaluate_on_samples(records)
            except FileNotFoundError as err:
                print(f"Error: {err}")
        elif choice == "4":
            model = analysis_service.load_model(retrain=True)
        elif choice == "5":
            analysis_service.finish_session(store, out_dir=str(OUT_DIR), show=show)
        elif choice == "6":
            paths = write_sample_images(str(RAW_DIR))
            print(f"Wrote {len(paths)} sample images to {RAW_DIR}/")
        elif choice == "0":
            if store.records:
                analysis_service.finish_session(
                    store, out_dir=str(OUT_DIR), show=False)
            print("Goodbye!")
            break
        else:
            print("Invalid option, please choose 0-6.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="WellnessVision - visual wellness analyzer")
    parser.add_argument("--image", help="analyse a single image")
    parser.add_argument("--batch", metavar="FOLDER", help="analyse every image in a folder")
    parser.add_argument("--rotate", type=float, default=0.0,
                        help="degrees to rotate before analysis (+ = counter-clockwise)")
    parser.add_argument("--preset", choices=sorted(CANNY_PRESETS), default="medium")
    parser.add_argument("--retrain", action="store_true", help="retrain the neural network")
    parser.add_argument("--no-show", action="store_true",
                        help="save figures without opening windows")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    show = not args.no_show

    if not (args.image or args.batch):
        analysis_service.ensure_samples()
        menu(show=show)
        return 0

    model = analysis_service.load_model(retrain=args.retrain)
    store = SessionStore()
    try:
        if args.image:
            analysis_service.analyze_path(
                args.image, model, store, out_dir=str(OUT_DIR),
                rotate=args.rotate, canny_preset=args.preset, show=show)
        if args.batch:
            records = analysis_service.analyze_folder(
                args.batch, model, store, out_dir=str(OUT_DIR), show=False)
            analysis_service.evaluate_on_samples(records)
    except (FileNotFoundError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    analysis_service.finish_session(store, out_dir=str(OUT_DIR), show=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
