from __future__ import annotations

from typing import Any, Optional

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def _as_1d(x: np.ndarray) -> np.ndarray:
    return np.asarray(x).reshape(-1)


def _safe_auc_pr(y: np.ndarray, s: np.ndarray) -> float:
    y = _as_1d(y).astype(int)
    s = _as_1d(s).astype(float)
    if y.max() == y.min():
        return float("nan")
    return float(average_precision_score(y, s))


def _safe_auc_roc(y: np.ndarray, s: np.ndarray) -> float:
    y = _as_1d(y).astype(int)
    s = _as_1d(s).astype(float)
    if y.max() == y.min():
        return float("nan")
    return float(roc_auc_score(y, s))


def _dilate_labels(labels: np.ndarray, width: int) -> np.ndarray:
    labels = _as_1d(labels).astype(int)
    if width <= 0:
        return labels
    n = labels.size
    out = labels.copy()
    idx = np.flatnonzero(labels == 1)
    for i in idx:
        lo = max(0, i - width)
        hi = min(n, i + width + 1)
        out[lo:hi] = 1
    return out


def vus_pr_approx(labels: np.ndarray, scores: np.ndarray, max_buffer: int = 100, n_buffers: int = 20) -> float:
    """Buffer-averaged PR-AUC, a practical approximation of VUS-PR.

    Liu & Paparrizos (NeurIPS 2024) recommend VUS-PR as the primary TSAD metric.
    When TSB-AD is installed we prefer its official `get_metrics` implementation.
    """
    labels = _as_1d(labels).astype(int)
    scores = _as_1d(scores).astype(float)
    if labels.max() == labels.min():
        return float("nan")
    widths = np.unique(np.linspace(0, max_buffer, n_buffers, dtype=int))
    values = [_safe_auc_pr(_dilate_labels(labels, int(w)), scores) for w in widths]
    values = [v for v in values if np.isfinite(v)]
    return float(np.mean(values)) if values else float("nan")


def pointwise_prf(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = _as_1d(y_true).astype(int)
    y_pred = _as_1d(y_pred).astype(int)
    tp = int(np.logical_and(y_true == 1, y_pred == 1).sum())
    fp = int(np.logical_and(y_true == 0, y_pred == 1).sum())
    fn = int(np.logical_and(y_true == 1, y_pred == 0).sum())
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "n_pred": int(y_pred.sum()),
        "n_true": int(y_true.sum()),
    }


def _events(binary: np.ndarray) -> list[tuple[int, int]]:
    x = _as_1d(binary).astype(int)
    events: list[tuple[int, int]] = []
    start = None
    for i, v in enumerate(x):
        if v == 1 and start is None:
            start = i
        elif v == 0 and start is not None:
            events.append((start, i - 1))
            start = None
    if start is not None:
        events.append((start, len(x) - 1))
    return events


def _iou(a: tuple[int, int], b: tuple[int, int]) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]) + 1)
    union = (a[1] - a[0] + 1) + (b[1] - b[0] + 1) - inter
    return inter / union if union else 0.0


def event_affiliation(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Event-level affiliation as described by Malacarne et al. on TELCO.

    A predicted event is a TP if it overlaps any ground-truth event, otherwise FP.
    An unmatched ground-truth event is an FN. This is more forgiving than pointwise F1.
    """
    gt = _events(y_true)
    pr = _events(y_pred)
    if not gt and not pr:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0, "tp": 0, "fp": 0, "fn": 0, "n_pred": 0, "n_true": 0}
    tp = 0
    matched = set()
    for p in pr:
        overlaps = [j for j, g in enumerate(gt) if _iou(p, g) > 0]
        if overlaps:
            tp += 1
            matched.add(max(overlaps, key=lambda j: _iou(p, gt[j])))
    fp = len(pr) - tp
    fn = len(gt) - len(matched)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "n_pred": len(pr),
        "n_true": len(gt),
    }


def _try_tsb_metrics(scores: np.ndarray, labels: np.ndarray, sliding_window: int) -> Optional[dict[str, float]]:
    try:
        from TSB_AD.evaluation.metrics import get_metrics
    except Exception:
        return None
    try:
        raw = get_metrics(_as_1d(scores), _as_1d(labels).astype(int), slidingWindow=sliding_window)
        return {str(k): float(v) if v is not None else float("nan") for k, v in raw.items()}
    except Exception:
        return None


def evaluate_scores(
    scores: np.ndarray,
    labels: np.ndarray,
    pred: Optional[np.ndarray] = None,
    sliding_window: int = 100,
) -> dict[str, Any]:
    """Threshold-independent metrics plus optional thresholded F1/affiliation."""
    scores = _as_1d(scores).astype(float)
    labels = _as_1d(labels).astype(int)
    n = min(scores.size, labels.size)
    scores, labels = scores[:n], labels[:n]

    metrics: dict[str, Any] = {
        "AUC-PR": _safe_auc_pr(labels, scores),
        "AUC-ROC": _safe_auc_roc(labels, scores),
        "VUS-PR-approx": vus_pr_approx(labels, scores, max_buffer=sliding_window),
        "metrics_backend": "sklearn-approx",
    }
    tsb = _try_tsb_metrics(scores, labels, sliding_window)
    if tsb:
        metrics.update(tsb)
        metrics["metrics_backend"] = "TSB-AD"
        if "VUS-PR" in tsb:
            metrics["VUS-PR"] = tsb["VUS-PR"]
    else:
        metrics["VUS-PR"] = metrics["VUS-PR-approx"]

    if pred is not None:
        pred = _as_1d(pred).astype(int)[:n]
        metrics["pointwise"] = pointwise_prf(labels, pred)
        metrics["affiliation"] = event_affiliation(labels, pred)
    return metrics


def aggregate_feature_metrics(
    per_feature: list[dict[str, Any]],
) -> dict[str, dict[str, float]]:
    """Macro / micro / union summaries in the C-MTAD-GAT TELCO style."""
    point = [m["pointwise"] for m in per_feature if "pointwise" in m]
    aff = [m["affiliation"] for m in per_feature if "affiliation" in m]

    def _macro(rows: list[dict[str, float]]) -> dict[str, float]:
        if not rows:
            return {}
        return {
            "precision": float(np.mean([r["precision"] for r in rows])),
            "recall": float(np.mean([r["recall"] for r in rows])),
            "f1": float(np.mean([r["f1"] for r in rows])),
        }

    def _micro(rows: list[dict[str, float]]) -> dict[str, float]:
        if not rows:
            return {}
        tp = sum(r["tp"] for r in rows)
        fp = sum(r["fp"] for r in rows)
        fn = sum(r["fn"] for r in rows)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        return {"precision": prec, "recall": rec, "f1": f1}

    return {
        "pointwise_macro": _macro(point),
        "pointwise_micro": _micro(point),
        "affiliation_macro": _macro(aff),
        "affiliation_micro": _micro(aff),
    }
