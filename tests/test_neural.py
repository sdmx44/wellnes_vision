"""Tests for the NumPy neural network."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.neural_classifier import (
    FEATURE_NAMES, backward_propagation, classify_metrics, compute_loss, forward_propagation,
    initialize_parameters, predict, relu, sigmoid, train, train_default_model,
)


class NetworkTests(unittest.TestCase):
    def test_activations(self):
        np.testing.assert_array_equal(relu(np.array([-2.0, 0.0, 3.0])), [0.0, 0.0, 3.0])
        self.assertAlmostEqual(float(sigmoid(np.array(0.0))), 0.5)
        self.assertTrue(np.isfinite(sigmoid(np.array([-1e4, 1e4]))).all())

    def test_forward_shapes_and_range(self):
        p = initialize_parameters(4, 6)
        A2, cache = forward_propagation(np.random.default_rng(0).random((4, 10)), p)
        self.assertEqual(A2.shape, (1, 10))
        self.assertTrue(((A2 > 0) & (A2 < 1)).all())
        self.assertEqual(cache["A1"].shape, (6, 10))

    def test_gradients_match_numerical_gradient(self):
        rng = np.random.default_rng(1)
        X, Y = rng.random((4, 12)), (rng.random((1, 12)) > 0.5).astype(float)
        p = initialize_parameters(4, 5, seed=3)
        A2, cache = forward_propagation(X, p)
        grads = backward_propagation(X, Y, p, cache)
        eps = 1e-6
        for name in ("W1", "b1", "W2", "b2"):
            idx = (0, 0)
            plus = {k: v.copy() for k, v in p.items()}
            minus = {k: v.copy() for k, v in p.items()}
            plus[name][idx] += eps
            minus[name][idx] -= eps
            num = (compute_loss(forward_propagation(X, plus)[0], Y)
                   - compute_loss(forward_propagation(X, minus)[0], Y)) / (2 * eps)
            self.assertAlmostEqual(grads["d" + name][idx], num, places=5)

    def test_loss_decreases_over_epochs(self):
        rng = np.random.default_rng(2)
        X = rng.random((4, 80))
        Y = (X[2:3] > 0.5).astype(float)
        _, losses = train(X, Y, epochs=400)
        self.assertLess(losses[-1], losses[0] * 0.5)
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(losses[:50], losses[1:51])))

    def test_default_model_generalises(self):
        params, report = train_default_model(n_samples=200, epochs=1500)
        self.assertGreater(report["val_accuracy"], 0.9)
        labels, probs = predict(np.zeros((len(FEATURE_NAMES), 3)), params)
        self.assertEqual(labels.shape, (1, 3))
        self.assertTrue(((probs >= 0) & (probs <= 1)).all())

    def test_quality_gate_rejects_empty_capture(self):
        p = initialize_parameters(4, 4)
        res = classify_metrics(p, {"foreground_ratio": 0.0, "edge_density": 0.0,
                                   "asymmetry": 0.0, "border_irregularity": 0.0})
        self.assertTrue(res["recapture"])
        self.assertEqual(res["label"], 1)


if __name__ == "__main__":
    unittest.main()
