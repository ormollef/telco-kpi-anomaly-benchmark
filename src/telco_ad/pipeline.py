from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from telco_ad.data import (
    download_all,
    download_tsb_m_eval_subset,
    download_tsb_m_tuning_subset,
    load_available_datasets,
    telco_status,
)
from telco_ad.data.loaders import load_tsb_file, load_tsb_named
from telco_ad.eval.metrics import evaluate_scores
from telco_ad.eval.threshold import exponential_quantile_threshold, scores_to_pred
from telco_ad.eval.tsb_protocol import (
    compare_to_published,
    load_eval_filenames,
    load_tuning_filenames,
    official_vus_pr,
    run_official_eval,
    summarize_distribution,
    summarize_seeds,
)
from telco_ad.models.baselines import run_baseline
from telco_ad.paths import CONFIG_DIR, OUTPUTS_DIR, RAW_DIR, RESULTS_DIR, ensure_dirs
from telco_ad.models.mtad_gat import (
    build_time_context,
    minmax_apply,
    minmax_fit,
    score_mtad_gat,
    train_mtad_gat,
)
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


def _apply_tuned_hparams(cfg: dict) -> dict:
    """Use Tuning-split winners when present. Never tune on Eval."""
    path = RESULTS_DIR / "neural_tune_best.json"
    if not path.exists():
        return cfg
    best = json.loads(path.read_text())
    out = dict(cfg)
    out["mtad_gat"] = dict(cfg["mtad_gat"])
    for key in ("window", "gru_hidden"):
        if key in best:
            out["mtad_gat"][key] = int(best[key])
    return out


def _neural_candidates(cfg: dict) -> list[SeriesBundle]:
    names = list(cfg.get("tsb", {}).get("neural_files") or [])
    bundles = load_tsb_named("m", names) if names else []
    if not bundles:
        bundles = load_available_datasets(n_tsb=0, include_synthetic_telco=False).get("tsb-ad-m", [])
    telco = load_available_datasets(n_tsb=0, include_synthetic_telco=False).get("telco", [])
    if telco:
        return telco[:1]
    return bundles[:2]


def _tsb_m_bundles(names: list[str]) -> list[SeriesBundle]:
    folder = RAW_DIR / "tsb-ad-m"
    bundles = []
    for name in names:
        path = folder / name
        if path.exists() and path.stat().st_size > 0:
            bundles.append(load_tsb_file(path))
    return bundles


def _mtad_cfg_for_bundle(cfg: dict, bundle: SeriesBundle) -> dict:
    mcfg = dict(cfg["mtad_gat"])
    if bundle.train_end > 2500:
        mcfg["stride"] = max(int(mcfg.get("stride", 1)), 4)
    return mcfg


def _train_score_neural(
    bundle: SeriesBundle,
    cfg: dict,
    seed: int,
    save_model: bool = True,
    verbose: bool = False,
) -> dict[str, Any]:
    mcfg = _mtad_cfg_for_bundle(cfg, bundle)
    lo, span = minmax_fit(bundle.values[: bundle.train_end])
    scaled = minmax_apply(bundle.values, lo, span)
    ctx = None
    if mcfg.get("use_context"):
        ctx = build_time_context(bundle.n_timesteps, bundle.timestamps)
    labels = bundle.labels.max(axis=1) if bundle.labels.ndim > 1 else bundle.labels.ravel()
    val_end = bundle.train_end
    val_start = bundle.val_end()
    set_seed(seed)
    model, extras = train_mtad_gat(
        train_values=scaled[:val_start],
        cfg=mcfg,
        val_values=scaled[val_start:val_end] if val_end > val_start else None,
        train_context=None if ctx is None else ctx[:val_start],
        val_context=None if ctx is None else ctx[val_start:val_end],
        seed=seed,
        verbose=verbose,
    )
    if save_model:
        out_dir = OUTPUTS_DIR / "mtad_gat" / bundle.name / f"seed{seed}"
        out_dir.mkdir(parents=True, exist_ok=True)
        import torch

        torch.save(model.state_dict(), out_dir / "model.pt")
    scores = score_mtad_gat(model, scaled, mcfg, context=ctx)
    official = official_vus_pr(scores, labels, data=bundle.values)
    history = extras.get("train_loss") or []
    source = ""
    if bundle.name.startswith("00") or "_MSL_" in bundle.name:
        source = "MSL"
    elif "_SMAP_" in bundle.name:
        source = "SMAP"
    elif "_TAO_" in bundle.name:
        source = "TAO"
    return {
        "file": f"{bundle.name}.csv" if not bundle.name.endswith(".csv") else bundle.name,
        "dataset": bundle.name,
        "source": source or bundle.source,
        "n": bundle.n_timesteps,
        "n_features": bundle.n_features,
        "detector": "MTAD-GAT (our reimplementation, compact)",
        "seed": int(seed),
        "epochs": int(mcfg.get("epochs", 0)),
        "window": int(mcfg.get("window", 0)),
        "gru_hidden": int(mcfg.get("gru_hidden", 0)),
        "is_real_telco": bundle.name == "TELCO",
        "notes": (
            "Compact reimplementation. Not C-MTAD-GAT. Not a ranking vs IForest/LOF/PCA. "
            + str(bundle.notes)
        ),
        "train_loss_first": history[0] if history else None,
        "train_loss_last": history[-1] if history else None,
        "VUS-PR": official.get("VUS-PR"),
        "AUC-PR": official.get("AUC-PR"),
        "protocol": "TSB-AD-M official (full series) + compact training budget",
        "split": "unknown",
    }


def _append_neural_row(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([row])
    header = not path.exists()
    df.to_csv(path, mode="a", header=header, index=False)


def _done_neural_keys(path: Path) -> set[tuple]:
    if not path.exists():
        return set()
    prev = pd.read_csv(path)
    keys = set()
    for _, r in prev.iterrows():
        keys.add(
            (
                str(r.get("dataset", "")),
                int(r.get("seed", -1)),
                int(r.get("window", -1)),
                int(r.get("gru_hidden", -1)),
                int(r.get("epochs", -1)),
            )
        )
    return keys


def run_neural(
    cfg: dict,
    eval_all: bool = False,
    resume: bool = True,
    out_csv: Path | None = None,
    eval_list: Path | None = None,
) -> pd.DataFrame:
    """Train compact MTAD-GAT. Default: the two smoke-test series in config.

    `eval_all=True` trains on the 26-file Eval subset. `eval_list` is a named
    Eval file list (v0.2: 173 files). Hyperparameters must come from Tuning
    (`run_neural_tune`), not from peeking at Eval VUS-PR. Train-loss is stored
    in the CSV and is not a comparison metric. Does not overwrite v0.1.1
    `neural_eval.csv` when `out_csv` is set.
    """
    from telco_ad.data.download import download_tsb_m_named

    try:
        import torch

        torch.set_num_threads(1)
    except Exception:
        pass

    use_eval = bool(eval_all or eval_list is not None)
    if use_eval:
        cfg = _apply_tuned_hparams(cfg)
        names = load_eval_filenames(eval_list)
        download_tsb_m_named(names)
        split = "eval"
        out_csv = out_csv or (RESULTS_DIR / "neural_eval.csv")
        folder = RAW_DIR / "tsb-ad-m"
        if not any((folder / n).exists() for n in names):
            raise RuntimeError("No TSB-AD-M Eval series found. Download TSB-AD-M.zip, then re-run.")
    else:
        names = None
        candidates = _neural_candidates(cfg)
        split = "smoke"
        out_csv = out_csv or (RESULTS_DIR / "neural.csv")
        if not candidates:
            raise RuntimeError("No multivariate series for MTAD-GAT. Download the TSB-AD-M eval subset first.")
    seeds = [int(s) for s in cfg.get("seeds", [cfg["seed"]])]
    done = _done_neural_keys(out_csv) if resume else set()
    rows: list[dict[str, Any]] = []
    if resume and out_csv.exists():
        rows = pd.read_csv(out_csv).to_dict("records")
    from tqdm import tqdm

    iterable = names if names is not None else [b.name for b in candidates]
    name_to_bundle = {} if names is not None else {b.name: b for b in candidates}

    for label in tqdm(iterable, desc=f"MTAD-GAT {split}"):
        try:
            if names is not None:
                path = folder / label
                bundle = load_tsb_file(path)
            else:
                bundle = name_to_bundle[label]
        except Exception as exc:  # noqa: BLE001 — keep the rest of a long eval
            row = {
                "file": label,
                "dataset": Path(label).stem,
                "detector": "MTAD-GAT (our reimplementation, compact)",
                "seed": -1,
                "VUS-PR": None,
                "notes": f"load failed: {exc}",
                "split": split,
                "protocol": "TSB-AD-M official (full series) + compact training budget",
            }
            rows.append(row)
            _append_neural_row(out_csv, row)
            continue
        mcfg = _mtad_cfg_for_bundle(cfg, bundle)
        key_hp = (int(mcfg.get("window", 0)), int(mcfg.get("gru_hidden", 0)), int(mcfg.get("epochs", 0)))
        for seed in seeds:
            key = (bundle.name, int(seed), *key_hp)
            if key in done:
                continue
            try:
                row = _train_score_neural(bundle, cfg, seed, save_model=not use_eval, verbose=False)
                row["split"] = split
            except Exception as exc:  # noqa: BLE001
                row = {
                    "file": f"{bundle.name}.csv" if not bundle.name.endswith(".csv") else bundle.name,
                    "dataset": bundle.name,
                    "detector": "MTAD-GAT (our reimplementation, compact)",
                    "seed": int(seed),
                    "window": key_hp[0],
                    "gru_hidden": key_hp[1],
                    "epochs": key_hp[2],
                    "VUS-PR": None,
                    "notes": f"score failed: {exc}",
                    "split": split,
                    "protocol": "TSB-AD-M official (full series) + compact training budget",
                }
            rows.append(row)
            _append_neural_row(out_csv, row)
            done.add(key)
        del bundle
    return pd.DataFrame(rows)


def run_neural_tune(cfg: dict, resume: bool = True) -> tuple[pd.DataFrame, dict[str, int]]:
    """Small grid on the laptop-sized TSB-AD-M Tuning subset. Do not use Eval here."""
    download_tsb_m_tuning_subset()
    names = load_tuning_filenames()
    bundles = _tsb_m_bundles(names)
    if not bundles:
        raise RuntimeError("No Tuning series extracted. Need TSB-AD-M.zip.")
    tune_cfg = dict(cfg.get("mtad_gat", {}).get("tune") or {})
    windows = [int(w) for w in tune_cfg.get("window", [32, 64])]
    grus = [int(g) for g in tune_cfg.get("gru_hidden", [64])]
    tune_epochs = int(tune_cfg.get("epochs", 10))
    tune_seed = int(tune_cfg.get("seed", 0))
    out_csv = RESULTS_DIR / "neural_tune.csv"
    done = _done_neural_keys(out_csv) if resume else set()
    rows: list[dict[str, Any]] = []
    if resume and out_csv.exists():
        rows = pd.read_csv(out_csv).to_dict("records")
    from tqdm import tqdm

    trials = [(window, gru, bundle) for window in windows for gru in grus for bundle in bundles]
    for window, gru, bundle in tqdm(trials, desc="MTAD-GAT tune"):
        trial = dict(cfg)
        trial["mtad_gat"] = dict(cfg["mtad_gat"])
        trial["mtad_gat"]["window"] = window
        trial["mtad_gat"]["gru_hidden"] = gru
        trial["mtad_gat"]["epochs"] = tune_epochs
        key = (bundle.name, tune_seed, window, gru, tune_epochs)
        if key in done:
            continue
        row = _train_score_neural(
            bundle, trial, tune_seed, save_model=False, verbose=False
        )
        row["split"] = "tuning"
        rows.append(row)
        _append_neural_row(out_csv, row)
        done.add(key)
    df = pd.DataFrame(rows)
    best = {"window": int(cfg["mtad_gat"]["window"]), "gru_hidden": int(cfg["mtad_gat"]["gru_hidden"])}
    if not df.empty:
        grouped = df.groupby(["window", "gru_hidden"])["VUS-PR"].median()
        win, gru = grouped.idxmax()
        best = {"window": int(win), "gru_hidden": int(gru), "median_vus_pr": float(grouped.max())}
        (RESULTS_DIR / "neural_tune_best.json").write_text(json.dumps(best, indent=2))
    return df, best


def write_neural_tables(df: pd.DataFrame, stem: str = "neural") -> None:
    """Mean, median, per-series table. Train-loss is kept in CSV only."""
    if df.empty:
        return
    work = df.copy()
    if "file" not in work.columns:
        work["file"] = work["dataset"]
    per_series = summarize_seeds(work)
    dist = summarize_distribution(work)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    per_series.to_csv(RESULTS_DIR / f"{stem}_mean_std.csv", index=False)
    if not dist.empty:
        dist.to_csv(RESULTS_DIR / f"{stem}_distribution.csv", index=False)
    show = per_series.drop(columns=[c for c in ["protocol"] if c in per_series.columns])
    _write_md_table(
        show,
        RESULTS_DIR / f"{stem}.md",
        "MTAD-GAT compact reimplementation (mean/median over seeds; not a ranking vs baselines)",
    )


def run_tsb_eval(
    cfg: dict,
    eval_list: Path | None = None,
    resume_csv: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Official-protocol IForest/LOF/PCA on a TSB-AD-M Eval file list."""
    names = load_eval_filenames(eval_list)
    from telco_ad.data.download import download_tsb_m_named

    download_tsb_m_named(names)
    folder = RAW_DIR / "tsb-ad-m"
    files = [folder / n for n in names if (folder / n).exists()]
    if not files:
        raise RuntimeError(
            f"No TSB-AD-M Eval series found ({len(names)} listed). "
            "Wait for data/raw/TSB-AD-M.zip, then re-run."
        )
    seeds = [int(s) for s in cfg.get("seeds", [0, 42, 123])]
    detectors = list(cfg.get("tsb", {}).get("eval_detectors") or ["IForest", "LOF", "PCA"])
    raw = run_official_eval(
        files,
        detectors=detectors,
        seeds=seeds,
        sliding_window=None,  # per-series find_length_rank(channel 0), as in Run_Detector_M.py
        resume_csv=resume_csv,
    )
    seed_summary = summarize_seeds(raw)
    per_file, vs_pub = compare_to_published(raw)
    return raw, seed_summary, per_file, vs_pub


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
                "TELCO files were not present. IEEE DataPort requires login; dblp lists "
                "access:closed. Paper numbers are copied from Malacarne et al., arXiv "
                "2605.00482, Tables VI and VIII. They are not reproduced here."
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
    report["telco"] = telco_status()
    (RESULTS_DIR / "download_report.json").write_text(json.dumps(report, indent=2))
    (RESULTS_DIR / "telco_status.json").write_text(json.dumps(report["telco"], indent=2))

    raw, seed_summary, per_file, vs_pub = run_tsb_eval(cfg)
    raw.to_csv(RESULTS_DIR / "tsb_ad_m_eval.csv", index=False)
    seed_summary.to_csv(RESULTS_DIR / "tsb_ad_m_eval_mean_std.csv", index=False)
    per_file.to_csv(RESULTS_DIR / "tsb_ad_m_vs_published.csv", index=False)
    vs_pub.to_csv(RESULTS_DIR / "tsb_ad_m_vs_published_summary.csv", index=False)
    _write_md_table(vs_pub, RESULTS_DIR / "tsb_ad_m_vs_published_summary.md", "TSB-AD-M vs published VUS-PR")
    _write_md_table(seed_summary, RESULTS_DIR / "tsb_ad_m_eval_mean_std.md", "TSB-AD-M Eval — mean ± std")

    neural = run_neural(cfg, eval_all=False, resume=True)
    neural.to_csv(RESULTS_DIR / "neural.csv", index=False)
    write_neural_tables(neural, stem="neural")

    comparison = write_comparison_table()
    comparison.to_csv(RESULTS_DIR / "comparison_with_paper.csv", index=False)
    _write_md_table(
        comparison,
        RESULTS_DIR / "comparison_with_paper.md",
        "C-MTAD-GAT TELCO tables (copied; not reproduced — DataPort access closed)",
    )
    return {
        "eval": RESULTS_DIR / "tsb_ad_m_eval.csv",
        "eval_summary": RESULTS_DIR / "tsb_ad_m_vs_published_summary.csv",
        "neural": RESULTS_DIR / "neural.csv",
        "comparison": RESULTS_DIR / "comparison_with_paper.csv",
        "telco_status": RESULTS_DIR / "telco_status.json",
    }
