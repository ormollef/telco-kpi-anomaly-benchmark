from __future__ import annotations

import numpy as np


def exponential_quantile_threshold(val_scores: np.ndarray, p: float = 0.99) -> float:
    """Label-free threshold from an exponential tail on validation residuals.

    Matches the calibration used by Malacarne et al. (C-MTAD-GAT):
    tau = -theta * ln(1-p) with theta = mean(validation scores).
    """
    scores = np.asarray(val_scores, dtype=float)
    scores = scores[np.isfinite(scores)]
    if scores.size == 0:
        return 0.0
    theta = float(np.mean(np.clip(scores, 0, None)))
    theta = max(theta, 1e-12)
    p = min(max(p, 1e-12), 1 - 1e-12)
    return float(-theta * np.log(1.0 - p))


def scores_to_pred(scores: np.ndarray, threshold: float) -> np.ndarray:
    return (np.asarray(scores, dtype=float) > threshold).astype(int)
