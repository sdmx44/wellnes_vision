"""From-scratch NumPy neural network for WellnessVision (Member 3).

A 2-layer network (ReLU hidden layer + Sigmoid output) trained with binary
cross-entropy and plain gradient descent, exactly as in the course notebook
``neural_network.ipynb``. It maps four normalised image metrics to the
probability that a capture should be re-checked.

Conventions: ``X`` has shape ``(n_features, m_samples)`` and ``Y`` has shape
``(1, m_samples)``.

NOT a medical device: the label only says "this capture looks lopsided /
ragged, look at it again", never a diagnosis.
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

import numpy as np

from .sample_generator import generate_dataset
from .segmentation_edges import analyze_image

Params = Dict[str, np.ndarray]

FEATURE_NAMES: Tuple[str, ...] = (
    "foreground_ratio", "edge_density", "asymmetry", "border_irregularity",
)
# Divisors that bring each metric to roughly [0, 1] before it enters the net.
FEATURE_SCALES: Dict[str, float] = {
    "foreground_ratio": 1.0,
    "edge_density": 0.02,
    "asymmetry": 0.15,
    "border_irregularity": 1.0,
}

LABELS: Dict[int, str] = {
    0: "Clear / Normal Framing",
    1: "High Asymmetry / Re-check Recommended",
}
RECAPTURE_LABEL = "Needs Re-capture (no clear subject found)"

DEFAULT_MODEL_PATH = os.path.join("data", "processed", "model_weights.npz")


# --------------------------------------------------------------------------- #
# Network building blocks
# --------------------------------------------------------------------------- #
def initialize_parameters(n_x: int, n_h: int = 8, n_y: int = 1, seed: int = 1) -> Params:
    """He-initialised weights (good for ReLU) and zero biases."""
    rng = np.random.default_rng(seed)
    return {
        "W1": rng.standard_normal((n_h, n_x)) * np.sqrt(2.0 / n_x),
        "b1": np.zeros((n_h, 1)),
        "W2": rng.standard_normal((n_y, n_h)) * np.sqrt(1.0 / n_h),
        "b2": np.zeros((n_y, 1)),
    }


def relu(z: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, z)


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))


def forward_propagation(X: np.ndarray, params: Params) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    """Z1 = W1 X + b1 -> A1 = ReLU(Z1) -> Z2 = W2 A1 + b2 -> A2 = sigmoid(Z2)."""
    Z1 = params["W1"] @ X + params["b1"]
    A1 = relu(Z1)
    Z2 = params["W2"] @ A1 + params["b2"]
    A2 = sigmoid(Z2)
    return A2, {"Z1": Z1, "A1": A1, "Z2": Z2, "A2": A2}


def compute_loss(A2: np.ndarray, Y: np.ndarray) -> float:
    """Binary cross-entropy averaged over the batch."""
    eps = 1e-12
    return float(-np.mean(Y * np.log(A2 + eps) + (1 - Y) * np.log(1 - A2 + eps)))


def backward_propagation(X: np.ndarray, Y: np.ndarray, params: Params,
                         cache: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """Gradients of the loss w.r.t. every parameter (chain rule, layer by layer)."""
    m = X.shape[1]
    dZ2 = cache["A2"] - Y
    dW2 = dZ2 @ cache["A1"].T / m
    db2 = dZ2.sum(axis=1, keepdims=True) / m
    dA1 = params["W2"].T @ dZ2
    dZ1 = dA1 * (cache["Z1"] > 0)
    dW1 = dZ1 @ X.T / m
    db1 = dZ1.sum(axis=1, keepdims=True) / m
    return {"dW1": dW1, "db1": db1, "dW2": dW2, "db2": db2}


def update_parameters(params: Params, grads: Dict[str, np.ndarray], learning_rate: float) -> Params:
    """One gradient-descent step."""
    return {name: params[name] - learning_rate * grads["d" + name] for name in params}


def train(X: np.ndarray, Y: np.ndarray, n_h: int = 8, epochs: int = 3000,
          learning_rate: float = 0.5, seed: int = 1, verbose: bool = False
          ) -> Tuple[Params, List[float]]:
    """Full-batch gradient descent. Returns ``(params, loss_history)``."""
    params = initialize_parameters(X.shape[0], n_h, Y.shape[0], seed)
    losses: List[float] = []
    for epoch in range(epochs):
        A2, cache = forward_propagation(X, params)
        losses.append(compute_loss(A2, Y))
        grads = backward_propagation(X, Y, params, cache)
        params = update_parameters(params, grads, learning_rate)
        if verbose and epoch % 500 == 0:
            print(f"  epoch {epoch:5d}  loss = {losses[-1]:.4f}")
    return params, losses


def predict(X: np.ndarray, params: Params, threshold: float = 0.5) -> Tuple[np.ndarray, np.ndarray]:
    """Return ``(labels, probabilities)``, both shaped ``(1, m)``."""
    probs, _ = forward_propagation(X, params)
    return (probs >= threshold).astype(int), probs


def accuracy(X: np.ndarray, Y: np.ndarray, params: Params) -> float:
    labels, _ = predict(X, params)
    return float(np.mean(labels == Y))


# --------------------------------------------------------------------------- #
# Features, training data and persistence
# --------------------------------------------------------------------------- #
def metrics_to_vector(metrics: Dict[str, float]) -> np.ndarray:
    """Normalised feature column ``(n_features, 1)`` from an analysis result."""
    values = [min(max(metrics[name] / FEATURE_SCALES[name], 0.0), 1.0) for name in FEATURE_NAMES]
    return np.array(values, dtype=np.float64).reshape(-1, 1)


def build_training_set(n_samples: int = 400, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    """Run the real image pipeline on synthetic captures -> ``(X, Y)``."""
    columns, labels = [], []
    for img, label, _kind in generate_dataset(n_samples, seed=seed):
        columns.append(metrics_to_vector(analyze_image(img)["metrics"]))
        labels.append(label)
    return np.hstack(columns), np.array(labels, dtype=np.float64).reshape(1, -1)


def train_default_model(n_samples: int = 400, seed: int = 0, epochs: int = 3000,
                        verbose: bool = False) -> Tuple[Params, Dict[str, object]]:
    """Train on an 80 / 20 split and report train / validation accuracy."""
    X, Y = build_training_set(n_samples, seed)
    order = np.random.default_rng(seed).permutation(X.shape[1])
    X, Y = X[:, order], Y[:, order]
    split = int(0.8 * X.shape[1])
    X_tr, Y_tr, X_va, Y_va = X[:, :split], Y[:, :split], X[:, split:], Y[:, split:]

    params, losses = train(X_tr, Y_tr, epochs=epochs, verbose=verbose)
    report = {
        "train_accuracy": accuracy(X_tr, Y_tr, params),
        "val_accuracy": accuracy(X_va, Y_va, params),
        "n_train": int(X_tr.shape[1]),
        "n_val": int(X_va.shape[1]),
        "losses": losses,
    }
    return params, report


def save_model(params: Params, path: str = DEFAULT_MODEL_PATH) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    np.savez(path, **params)


def load_model(path: str = DEFAULT_MODEL_PATH) -> Params:
    with np.load(path) as data:
        return {name: data[name] for name in ("W1", "b1", "W2", "b2")}


def get_model(path: str = DEFAULT_MODEL_PATH, retrain: bool = False
              ) -> Tuple[Params, Optional[Dict[str, object]]]:
    """Load cached weights, or train (and cache) a fresh model.

    Returns ``(params, report)``; ``report`` is ``None`` when weights were loaded.
    """
    if not retrain and os.path.isfile(path):
        try:
            return load_model(path), None
        except (KeyError, ValueError, OSError):
            pass  # corrupt cache -> retrain below
    params, report = train_default_model()
    save_model(params, path)
    return params, report


# --------------------------------------------------------------------------- #
# Classification of one analysed image
# --------------------------------------------------------------------------- #
def classify_metrics(params: Params, metrics: Dict[str, float]) -> Dict[str, object]:
    """Turn metrics into an actionable flag.

    A quality gate runs first: if there is essentially no subject (or the
    subject fills the whole frame) the capture is rejected as *Needs Re-capture*
    instead of being scored.
    """
    ratio = metrics["foreground_ratio"]
    if ratio < 0.005 or ratio > 0.90:
        return {"label": 1, "label_name": RECAPTURE_LABEL, "probability": 1.0, "recapture": True}

    labels, probs = predict(metrics_to_vector(metrics), params)
    label = int(labels[0, 0])
    return {"label": label, "label_name": LABELS[label],
            "probability": float(probs[0, 0]), "recapture": False}
