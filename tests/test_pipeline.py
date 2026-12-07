"""Tests for preprocessing, segmentation/edges and the full image pipeline."""
import os
import sys
import tempfile
import unittest

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.preprocessing import load_and_inspect, rotate_image, standardize_size, to_grayscale_and_blur
from src.sample_generator import generate_image
from src.segmentation_edges import (
    CANNY_PRESETS, PREWITT_X, PREWITT_Y, analyze_image, apply_thresholding, asymmetry_score,
    canny_edges, canny_with_preset, foreground_ratio, prewitt_edges, sobel_edges,
)
from src.webcam_realtime import process_frame


class PreprocessingTests(unittest.TestCase):
    def test_load_and_inspect(self):
        img = np.full((40, 60, 3), 128, np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "a.png")
            cv2.imwrite(path, img)
            loaded, info = load_and_inspect(path)
        self.assertEqual(info, ((60, 40), 3, "uint8"))
        self.assertEqual(loaded.shape, (40, 60, 3))

    def test_missing_and_corrupt_files_raise(self):
        with self.assertRaises(FileNotFoundError):
            load_and_inspect("does_not_exist.png")
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.png")
            with open(bad, "wb") as f:
                f.write(b"not an image")
            with self.assertRaises(ValueError):
                load_and_inspect(bad)

    def test_rotation_keeps_shape_and_round_trips_centre(self):
        img = np.zeros((100, 100, 3), np.uint8)
        cv2.circle(img, (50, 50), 20, (255, 255, 255), -1)
        rotated = rotate_image(img, 30)
        self.assertEqual(rotated.shape, img.shape)
        back = rotate_image(rotated, -30)
        self.assertGreater(back[50, 50].mean(), 200)

    def test_gray_and_blur(self):
        img = np.random.default_rng(0).integers(0, 255, (50, 50, 3), dtype=np.uint8)
        gray, blurred = to_grayscale_and_blur(img, 4)      # even -> bumped to 5
        self.assertEqual(gray.ndim, 2)
        self.assertLess(blurred.std(), gray.std())

    def test_standardize_only_shrinks(self):
        self.assertEqual(standardize_size(np.zeros((1000, 500, 3), np.uint8), 640).shape[:2], (640, 320))
        self.assertEqual(standardize_size(np.zeros((100, 50, 3), np.uint8), 640).shape[:2], (100, 50))


class SegmentationTests(unittest.TestCase):
    def setUp(self):
        self.img = np.zeros((100, 100), np.uint8)
        self.img[:, 50:] = 200                              # vertical step edge

    def test_threshold_is_binary_and_respects_value(self):
        _, b = apply_thresholding(self.img, 127)
        self.assertEqual(set(np.unique(b)), {0, 255})
        self.assertAlmostEqual(foreground_ratio(b), 0.5)
        _, b_high = apply_thresholding(self.img, 210)
        self.assertEqual(foreground_ratio(b_high), 0.0)

    def test_sobel_and_prewitt_find_vertical_edge(self):
        for func in (sobel_edges, prewitt_edges):
            gx, gy, mag = func(self.img)
            self.assertGreater(mag[:, 49:51].mean(), 100)
            self.assertEqual(mag[:, :40].max(), 0)
            self.assertGreater(gx.sum(), gy.sum())

    def test_prewitt_kernels(self):
        self.assertEqual(PREWITT_X.shape, (3, 3))
        self.assertEqual(PREWITT_X.sum(), 0)
        self.assertTrue(np.array_equal(PREWITT_Y, PREWITT_X.T))

    def test_canny_presets_are_ordered_by_strictness(self):
        rng = np.random.default_rng(1)
        noisy = cv2.GaussianBlur(rng.integers(0, 255, (120, 120), dtype=np.uint8), (5, 5), 0)
        counts = [np.count_nonzero(canny_with_preset(noisy, p)) for p in ("low", "medium", "high")]
        self.assertGreaterEqual(counts[0], counts[1])
        self.assertGreaterEqual(counts[1], counts[2])
        self.assertEqual(set(CANNY_PRESETS), {"low", "medium", "high"})
        with self.assertRaises(KeyError):
            canny_with_preset(noisy, "extreme")
        self.assertTrue(np.array_equal(canny_edges(noisy, 50, 150), canny_with_preset(noisy, "low")))

    def test_asymmetry_symmetric_vs_lopsided(self):
        sym = np.zeros((60, 60), np.uint8)
        cv2.circle(sym, (30, 30), 20, 255, -1)
        lop = sym.copy()
        cv2.circle(lop, (55, 30), 4, 255, -1)               # bump on the right only
        lop[:, :20] = 0
        self.assertLess(asymmetry_score(sym), 0.02)
        self.assertGreater(asymmetry_score(lop), 0.05)
        self.assertEqual(asymmetry_score(np.zeros((10, 10), np.uint8)), 0.0)


class FullPipelineTests(unittest.TestCase):
    def test_flagged_images_score_higher_asymmetry(self):
        rng = np.random.default_rng(5)
        for kind in ("spot", "posture"):
            clear = np.mean([analyze_image(generate_image(kind, False, rng))["metrics"]["asymmetry"]
                             for _ in range(8)])
            flag = np.mean([analyze_image(generate_image(kind, True, rng))["metrics"]["asymmetry"]
                            for _ in range(8)])
            self.assertGreater(flag, clear, kind)

    def test_blank_image_has_no_subject(self):
        result = analyze_image(np.full((80, 80, 3), 200, np.uint8))
        self.assertEqual(result["metrics"]["asymmetry"], 0.0)
        self.assertEqual(result["metrics"]["foreground_ratio"], 0.0)

    def test_webcam_process_frame(self):
        frame = np.zeros((90, 120, 3), np.uint8)
        cv2.rectangle(frame, (30, 20), (90, 70), (255, 255, 255), -1)
        view, edges, density = process_frame(frame, 200, 50)   # reversed thresholds tolerated
        self.assertEqual(view.shape, (90, 240, 3))
        self.assertGreater(density, 0)
        self.assertEqual(edges.shape, (90, 120))


if __name__ == "__main__":
    unittest.main()
