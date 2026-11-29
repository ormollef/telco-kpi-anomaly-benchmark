from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from telco_ad.data import download_all, load_available_datasets
from telco_ad.eval.metrics import aggregate_feature_metrics, evaluate_scores
from telco_ad.eval.threshold import exponential_quantile_threshold, scores_to_pred
from telco_ad.models.baselines import run_baseline
from telco_ad.models.mtad_gat import (
    build_time_context,
    minmax_apply,
    minmax_fit,
    score_mtad_gat,
    train_mtad_gat,
)
from telco_ad.paths import CONFIG_DIR, OUTPUTS_DIR, RESULTS_DIR, ensure_dirs
from telco_ad.schema import SeriesBundle
from telco_ad.seed import set_seed


def load_config(path: Path | None = None) -> dict:
    cfg_path = path or (CONFIG_DIR / "default.yaml")
    with cfg_path.open() as f:
        return yaml.safe_load(f)


def _score_and_eval(
    scores: np.ndarray,
    bundle: SeriesBundle,
    sliding_window: int,
    p: float,
    feature_index: int | None = None,
) -> dict[str, Any]:
    if feature_index is None:
        labels = bundle.labels.max(axis=1)
    else:
        col = min(int(feature_index), bundle.labels.shape[1] - 1)
        labels = bundle.labels[:, col]
    if labels.shape[0] != scores.shape[0]:
        n = min(labels.shape[0], scores.shape[0])
        labels, scores = labels[:n], scores[:n]
    val_end = bundle.train_end
    val_start = bundle.val_end()
    val_scores = scores[val_start:val_end] if val_end > val_start else scores[:val_end]
    tau = exponential_quantile_threshold(val_scores, p=p)
    pred = scores_to_pred(scores, tau)
    test_scores = scores[bundle.train_end :]
    test_labels = labels[bundle.train_end :]
    test_pred = pred[bundle.train_end :]
    metrics = evaluate_scores(test_scores, test_labels, pred=test_pred, sliding_window=sliding_window)
    metrics["threshold"] = tau
    metrics["n_test"] = int(test_labels.size)
    metrics["prevalence"] = float(test_labels.mean()) if test_labels.size else 0.0
    return metrics


def run_week1(cfg: dict) -> pd.DataFrame:
    """IForest on several TSB-AD series; record VUS-PR."""
    bundles = load_available_datasets(n_tsb=int(cfg["tsb"]["n_series"]))["tsb-ad-u"]
    if not bundles:
        raise RuntimeError("No TSB-AD-U series found. Run download first.")
    rows = []
    window = int(cfg["baselines"]["iforest_window"])
    for bundle in bundles:
        scores, backend = run_baseline(
            "IForest",
            bundle.values,
            window=window,
            seed=int(cfg["seed"]),
            n_estimators=int(cfg["baselines"]["iforest_n_estimators"]),
        )
        metrics = _score_and_eval(
            scores,
            bundle,
            sliding_window=int(cfg["sliding_window_vus"]),
            p=float(cfg["threshold"]["p"]),
        )
        rows.append(
            {
                "dataset": bundle.name,
                "source": bundle.source,
                "detector": "IForest",
                "backend": backend,
                "n": bundle.n_timesteps,
                "train_end": bundle.train_end,
                "VUS-PR": metrics.get("VUS-PR"),
                "AUC-PR": metrics.get("AUC-PR"),
                "AUC-ROC": metrics.get("AUC-ROC"),
                "pointwise_f1": metrics.get("pointwise", {}).get("f1"),
                "affiliation_f1": metrics.get("affiliation", {}).get("f1"),
                "metrics_backend": metrics.get("metrics_backend"),
            }
        )
    return pd.DataFrame(rows)


def run_baselines(cfg: dict) -> pd.DataFrame:
    datasets = load_available_datasets(n_tsb=int(cfg["tsb"]["n_series"]))
    detectors = list(cfg["tsb"]["detectors"])
    rows = []
    window = int(cfg["baselines"]["iforest_window"])
    for group, bundles in datasets.items():
        for bundle in bundles:
            n_feat = min(bundle.n_features, 8)
            for det in detectors:
                per_feat_scores = []
                for f in range(n_feat):
                    scores, backend = run_baseline(
                        det,
                        bundle.values[:, f : f + 1],
                        window=window,
                        seed=int(cfg["seed"]),
                    )
                    per_feat_scores.append(scores)
                    metrics = _score_and_eval(
                        scores,
                        bundle,
                        sliding_window=int(cfg["sliding_window_vus"]),
                        p=float(cfg["threshold"]["p"]),
                        feature_index=f,
                    )
                    rows.append(
                        {
                            "group": group,
                            "dataset": bundle.name,
                            "feature": bundle.feature_names[f],
                            "detector": det,
                            "backend": backend,
                            "is_real_telco": bundle.name == "TELCO",
                            "notes": bundle.notes,
                            "VUS-PR": metrics.get("VUS-PR"),
                            "AUC-PR": metrics.get("AUC-PR"),
                            "pointwise_f1": metrics.get("pointwise", {}).get("f1"),
                            "affiliation_f1": metrics.get("affiliation", {}).get("f1"),
                            "n_pred": metrics.get("pointwise", {}).get("n_pred"),
                            "n_true": metrics.get("pointwise", {}).get("n_true"),
                            "metrics_backend": metrics.get("metrics_backend"),
                        }
                    )
                if n_feat > 1:
                    mean_scores = np.mean(np.stack(per_feat_scores, axis=1), axis=1)
                    union_labels = (bundle.labels.max(axis=1) > 0).astype(int)
                    tmp = SeriesBundle(
                        name=bundle.name + "#union",
                        values=bundle.values.mean(axis=1),
                        labels=union_labels,
                        train_end=bundle.train_end,
                        source=bundle.source,
                    )
                    metrics = _score_and_eval(
                        mean_scores,
                        tmp,
                        sliding_window=int(cfg["sliding_window_vus"]),
                        p=float(cfg["threshold"]["p"]),
                    )
                    rows.append(
                        {
                            "group": group,
                            "dataset": bundle.name,
                            "feature": "UNION",
                            "detector": det,
                            "backend": "mean-of-univariate",
                            "is_real_telco": bundle.name == "TELCO",
                            "notes": bundle.notes,
                            "VUS-PR": metrics.get("VUS-PR"),
                            "AUC-PR": metrics.get("AUC-PR"),
                            "pointwise_f1": metrics.get("pointwise", {}).get("f1"),
                            "affiliation_f1": metrics.get("affiliation", {}).get("f1"),
                            "n_pred": metrics.get("pointwise", {}).get("n_pred"),
                            "n_true": metrics.get("pointwise", {}).get("n_true"),
                            "metrics_backend": metrics.get("metrics_backend"),
                        }
                    )
    return pd.DataFrame(rows)


def run_neural(cfg: dict) -> pd.DataFrame:
    datasets = load_available_datasets(n_tsb=4)
    candidates: list[SeriesBundle] = []
    for key in ("telco", "tsb-ad-m", "cooper", "synthetic"):
        candidates.extend(datasets.get(key, []))
    if not candidates:
        # last resort: concatenate a few univariate TSB series into a toy multivariate
        uni = datasets.get("tsb-ad-u", [])[:3]
        if uni:
            n = min(b.n_timesteps for b in uni)
            values = np.stack([b.values[:n, 0] for b in uni], axis=1)
            labels = np.stack([b.labels[:n, 0] for b in uni], axis=1)
            candidates = [
                SeriesBundle(
                    name="toy_multivariate_from_TSB",
                    values=values,
                    labels=labels,
                    train_end=min(b.train_end for b in uni),
                    source="constructed",
                    notes="Fallback multivariate bundle from TSB-AD-U series.",
                )
            ]
    rows = []
    mcfg = dict(cfg["mtad_gat"])
    for bundle in candidates[:1]:
        n_keep = min(bundle.n_features, 8)
        values = bundle.values[:, :n_keep]
        labels = bundle.labels if bundle.labels.shape[1] == 1 else bundle.labels[:, :n_keep]
        bundle = SeriesBundle(
            name=bundle.name,
            values=values,
            labels=labels,
            train_end=bundle.train_end,
            feature_names=bundle.feature_names[:n_keep],
            timestamps=bundle.timestamps,
            source=bundle.source,
            notes=bundle.notes,
        )
        if bundle.train_end > 2500:
            mcfg["stride"] = max(int(mcfg.get("stride", 1)), 4)
        lo, span = minmax_fit(bundle.values[: bundle.train_end])
        scaled = minmax_apply(bundle.values, lo, span)
        ctx = None
        if mcfg.get("use_context"):
            ctx = build_time_context(bundle.n_timesteps, bundle.timestamps)
        val_end = bundle.train_end
        val_start = bundle.val_end()
        model, extras = train_mtad_gat(
            train_values=scaled[:val_start],
            cfg=mcfg,
            val_values=scaled[val_start:val_end] if val_end > val_start else None,
            train_context=None if ctx is None else ctx[:val_start],
            val_context=None if ctx is None else ctx[val_start:val_end],
            seed=int(cfg["seed"]),
        )
        out_dir = OUTPUTS_DIR / "mtad_gat" / bundle.name
        out_dir.mkdir(parents=True, exist_ok=True)
        import torch

        torch.save(model.state_dict(), out_dir / "model.pt")
        scores = score_mtad_gat(model, scaled, mcfg, context=ctx)
        # Per-feature evaluation uses the same scalar score (shared model).
        per_feat = []
        n_feat = min(bundle.n_features, 8)
        for f in range(n_feat):
            metrics = _score_and_eval(
                scores,
                bundle,
                sliding_window=int(cfg["sliding_window_vus"]),
                p=float(cfg["threshold"]["p"]),
                feature_index=f,
            )
            per_feat.append(metrics)
            rows.append(
                {
                    "dataset": bundle.name,
                    "feature": bundle.feature_names[f],
                    "detector": "MTAD-GAT (our reimplementation)",
                    "is_real_telco": bundle.name == "TELCO",
                    "notes": bundle.notes,
                    "train_loss": extras.get("train_loss", [None])[-1],
                    "VUS-PR": metrics.get("VUS-PR"),
                    "AUC-PR": metrics.get("AUC-PR"),
                    "pointwise_f1": metrics.get("pointwise", {}).get("f1"),
                    "affiliation_f1": metrics.get("affiliation", {}).get("f1"),
                    "n_pred": metrics.get("pointwise", {}).get("n_pred"),
                    "n_true": metrics.get("pointwise", {}).get("n_true"),
                    "metrics_backend": metrics.get("metrics_backend"),
                }
            )
        agg = aggregate_feature_metrics(per_feat)
        rows.append(
            {
                "dataset": bundle.name,
                "feature": "MACRO",
                "detector": "MTAD-GAT (our reimplementation)",
                "is_real_telco": bundle.name == "TELCO",
                "notes": bundle.notes,
                "train_loss": extras.get("train_loss", [None])[-1],
                "VUS-PR": float(np.nanmean([m.get("VUS-PR", np.nan) for m in per_feat])),
                "AUC-PR": float(np.nanmean([m.get("AUC-PR", np.nan) for m in per_feat])),
                "pointwise_f1": agg.get("pointwise_macro", {}).get("f1"),
                "affiliation_f1": agg.get("affiliation_macro", {}).get("f1"),
                "n_pred": None,
                "n_true": None,
                "metrics_backend": per_feat[0].get("metrics_backend") if per_feat else None,
            }
        )
    return pd.DataFrame(rows)


def write_comparison_table() -> pd.DataFrame:
    paper = pd.read_csv(RESULTS_DIR / "paper_reported_telco.csv")
    ours_path = RESULTS_DIR / "neural.csv"
    ours = pd.read_csv(ours_path) if ours_path.exists() else pd.DataFrame()
    telco_ours = ours[ours.get("is_real_telco", False) == True] if not ours.empty and "is_real_telco" in ours.columns else pd.DataFrame()
    rows = []
    for _, r in paper.iterrows():
        row = r.to_dict()
        row["ours_available"] = not telco_ours.empty
        if telco_ours.empty:
            row["ours_value"] = None
            row["match_note"] = (
                "Real TELCO files were not present. Paper numbers are copied from "
                "Malacarne et al., arXiv 2605.00482, Tables VI and VIII. Our MTAD-GAT "
                "run is on open fallback data; it is not a reproduction of these cells."
            )
        else:
            metric = str(r["metric"])
            subset = telco_ours[telco_ours["feature"] == "MACRO"]
            if subset.empty:
                subset = telco_ours
            if "affiliation" in metric:
                row["ours_value"] = float(subset["affiliation_f1"].iloc[0]) if len(subset) else None
            else:
                row["ours_value"] = float(subset["pointwise_f1"].iloc[0]) if len(subset) else None
            row["match_note"] = (
                "Compare with caution: our MTAD-GAT uses compact hyperparameters "
                "(window=32, GRU=64, few epochs), not the paper's TELCO config."
            )
        rows.append(row)
    return pd.DataFrame(rows)


def _markdown_table(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    lines = [header, sep]
    for _, row in df.iterrows():
        cells = []
        for c in df.columns:
            v = row[c]
            if isinstance(v, float):
                cells.append("" if pd.isna(v) else f"{v:.4f}")
            else:
                cells.append("" if pd.isna(v) else str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _write_md_table(df: pd.DataFrame, path: Path, title: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = [c for c in df.columns if c != "notes"]
    lines = [f"# {title}", "", _markdown_table(df[cols]), ""]
    if "notes" in df.columns and df["notes"].astype(str).str.len().gt(0).any():
        lines.append("Notes from loaders are preserved in the CSV companion file.")
    path.write_text("\n".join(lines))


def reproduce(cfg: dict | None = None) -> dict[str, Path]:
    ensure_dirs()
    cfg = cfg or load_config()
    set_seed(int(cfg["seed"]))
    report = download_all()
    (RESULTS_DIR / "download_report.json").write_text(json.dumps(report, indent=2))

    week1 = run_week1(cfg)
    week1.to_csv(RESULTS_DIR / "week1_iforest_tsb.csv", index=False)
    _write_md_table(week1, RESULTS_DIR / "week1_iforest_tsb.md", "Week 1 — IForest on TSB-AD-U")

    baselines = run_baselines(cfg)
    baselines.to_csv(RESULTS_DIR / "baselines.csv", index=False)
    _write_md_table(baselines, RESULTS_DIR / "baselines.md", "Week 2 — Baseline detectors")

    neural = run_neural(cfg)
    neural.to_csv(RESULTS_DIR / "neural.csv", index=False)
    _write_md_table(neural, RESULTS_DIR / "neural.md", "Week 3 — MTAD-GAT reimplementation")

    comparison = write_comparison_table()
    comparison.to_csv(RESULTS_DIR / "comparison_with_paper.csv", index=False)
    _write_md_table(comparison, RESULTS_DIR / "comparison_with_paper.md", "Week 4 — Comparison with C-MTAD-GAT paper")
    return {
        "week1": RESULTS_DIR / "week1_iforest_tsb.csv",
        "baselines": RESULTS_DIR / "baselines.csv",
        "neural": RESULTS_DIR / "neural.csv",
        "comparison": RESULTS_DIR / "comparison_with_paper.csv",
    }
