from __future__ import annotations

import math
from typing import Optional

import numpy as np
from sklearn.covariance import EllipticEnvelope
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler


def _window_matrix(x: np.ndarray, window: int) -> np.ndarray:
    """Convert (T, F) into overlapping flattened windows of length `window`."""
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    t, f = x.shape
    window = max(1, min(int(window), t))
    if window == 1:
        return x
    n = t - window + 1
    out = np.empty((n, window * f), dtype=float)
    for i in range(n):
        out[i] = x[i : i + window].reshape(-1)
    return out


def _pad_window_scores(scores: np.ndarray, n_samples: int, window: int) -> np.ndarray:
    if scores.size >= n_samples:
        return scores[:n_samples]
    left = math.ceil((window - 1) / 2)
    right = (window - 1) // 2
    padded = np.concatenate(
        [np.full(left, scores[0], dtype=float), scores, np.full(right, scores[-1], dtype=float)]
    )
    if padded.size < n_samples:
        padded = np.pad(padded, (0, n_samples - padded.size), mode="edge")
    return padded[:n_samples]


def _try_tsb_iforest(x: np.ndarray, seed: int) -> Optional[np.ndarray]:
    try:
        from TSB_AD.model_wrapper import run_Unsupervise_AD
    except Exception:
        return None
    try:
        scores = run_Unsupervise_AD("IForest", np.asarray(x, dtype=float))
        return np.asarray(scores, dtype=float).reshape(-1)
    except Exception:
        return None


def isolation_forest_scores(
    x: np.ndarray,
    window: int = 64,
    n_estimators: int = 100,
    seed: int = 42,
    prefer_tsb: bool = True,
) -> tuple[np.ndarray, str]:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    if prefer_tsb:
        tsb = _try_tsb_iforest(x, seed)
        if tsb is not None and tsb.size == x.shape[0]:
            return tsb, "TSB-AD.IForest"
    windows = _window_matrix(x, window)
    scaler = StandardScaler()
    windows = scaler.fit_transform(windows)
    model = IsolationForest(
        n_estimators=n_estimators,
        random_state=seed,
        n_jobs=-1,
        contamination="auto",
    )
    model.fit(windows)
    raw = -model.decision_function(windows)  # higher = more anomalous
    return _pad_window_scores(raw, x.shape[0], window), "sklearn.IsolationForest"


def lof_scores(x: np.ndarray, window: int = 64, n_neighbors: int = 20) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    windows = _window_matrix(x, window)
    scaler = StandardScaler()
    windows = scaler.fit_transform(windows)
    n_neighbors = max(2, min(int(n_neighbors), windows.shape[0] - 1))
    model = LocalOutlierFactor(n_neighbors=n_neighbors, novelty=False, n_jobs=-1)
    model.fit(windows)
    raw = -model.negative_outlier_factor_
    return _pad_window_scores(raw, x.shape[0], window)


def pca_scores(x: np.ndarray, window: int = 64, n_components: float | int = 0.5) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    windows = _window_matrix(x, window)
    scaler = StandardScaler()
    windows = scaler.fit_transform(windows)
    n_feat = windows.shape[1]
    if isinstance(n_components, float) and 0 < n_components < 1:
        k = max(1, int(n_feat * n_components))
    else:
        k = int(n_components)
    k = max(1, min(k, n_feat, windows.shape[0] - 1))
    pca = PCA(n_components=k, random_state=0)
    z = pca.fit_transform(windows)
    recon = pca.inverse_transform(z)
    raw = np.mean((windows - recon) ** 2, axis=1)
    return _pad_window_scores(raw, x.shape[0], window)


def elliptic_envelope_scores(x: np.ndarray, seed: int = 42) -> np.ndarray:
    """Simple pointwise robust-covariance baseline (no windows)."""
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    scaler = StandardScaler()
    xs = scaler.fit_transform(x)
    try:
        model = EllipticEnvelope(random_state=seed, contamination=0.05, support_fraction=0.8)
        model.fit(xs)
        return -model.decision_function(xs)
    except Exception:
        # Fall back to Mahalanobis via empirical covariance.
        cov = np.cov(xs, rowvar=False)
        if cov.ndim == 0:
            cov = np.array([[float(cov) + 1e-6]])
        cov = cov + 1e-6 * np.eye(xs.shape[1])
        inv = np.linalg.pinv(cov)
        mu = xs.mean(axis=0)
        diff = xs - mu
        return np.einsum("ij,jk,ik->i", diff, inv, diff)


def run_baseline(
    name: str,
    x: np.ndarray,
    window: int = 64,
    seed: int = 42,
    **kwargs,
) -> tuple[np.ndarray, str]:
    key = name.lower().replace("-", "").replace("_", "")
    if key in {"iforest", "isolationforest"}:
        return isolation_forest_scores(x, window=window, seed=seed, **kwargs)
    if key == "lof":
        return lof_scores(x, window=window, n_neighbors=int(kwargs.get("n_neighbors", 20))), "sklearn.LOF"
    if key == "pca":
        return pca_scores(x, window=window, n_components=kwargs.get("n_components", 0.5)), "sklearn.PCA"
    if key in {"ee", "elliptic", "robustcov"}:
        return elliptic_envelope_scores(x, seed=seed), "sklearn.EllipticEnvelope"
    raise ValueError(f"Unknown baseline: {name}")
