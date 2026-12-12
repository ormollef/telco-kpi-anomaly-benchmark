"""Official TSB-AD multivariate protocol.

This is the evaluation used to sanity-check our pipeline against the published
TSB-AD-M VUS-PR table (`multi_mergedTable_VUS-PR.csv`). It is *not* the
TELCO-style test-split + exponential-quantile protocol.

Matching TSB-AD `main.py` + `Optimal_Multi_algo_HP_dict` (HP_list.py):

- unsupervised detectors are scored on the **full** series
- IForest / LOF / PCA come from `TSB_AD` with the published multivariate HPs
- scores are min-max scaled to [0, 1]
- metrics come from `TSB_AD.evaluation.metrics.get_metrics` with
  slidingWindow = find_length_rank(channel 0), as in Run_Detector_M.py

IForest's TSB-AD wrapper does not expose `random_state`; the class default is 0.
We instantiate `TSB_AD.models.IForest.IForest` directly so multi-seed runs are
possible. Seed 0 is the number that should be compared to the published table.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from telco_ad.paths import CONFIG_DIR, RESULTS_DIR

# TSB-AD-M Eval filenames: "{index}_{Dataset}_id_...csv"
_TSB_FAMILY_RE = re.compile(r"^\d+_([^_]+)_")

# TSB_AD.HP_list.Optimal_Multi_algo_HP_dict (package 1.5)
MULTI_HP = {
    "IForest": {"slidingWindow": 100, "n_estimators": 25, "max_features": 0.8},
    "LOF": {"slidingWindow": 1, "n_neighbors": 50, "metric": "euclidean"},
    "PCA": {"slidingWindow": 100, "n_components": 0.25},
}

OFFICIAL_IFOREST_SEED = 0
PUBLISHED_TABLE = RESULTS_DIR / "reference" / "tsb_ad_m_published_vus_pr.csv"
EVAL_LIST = CONFIG_DIR / "tsb_ad_m_eval_subset.txt"
TUNING_LIST = CONFIG_DIR / "tsb_ad_m_tuning_subset.txt"

# Mean absolute VUS-PR error above this flags a protocol mismatch.
SANITY_MAE_WARN = 0.08


def load_named_list(path: Path) -> list[str]:
    names = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        names.append(line)
    return names


def load_eval_filenames(path: Path | None = None) -> list[str]:
    return load_named_list(path or EVAL_LIST)


def tsb_dataset_family(filename: str) -> str:
    """Dataset family encoded in a TSB-AD-M Eval filename (MSL, SMAP, Exathlon, …)."""
    stem = Path(str(filename)).name
    match = _TSB_FAMILY_RE.match(stem)
    return match.group(1) if match else "unknown"


def load_tuning_filenames(path: Path | None = None) -> list[str]:
    return load_named_list(path or TUNING_LIST)


def _minmax(scores: np.ndarray) -> np.ndarray:
    s = np.asarray(scores, dtype=float).reshape(-1, 1)
    if not np.isfinite(s).all() or s.size == 0:
        return np.asarray(scores, dtype=float).ravel()
    if float(s.max()) == float(s.min()):
        return np.zeros(s.shape[0], dtype=float)
    return MinMaxScaler(feature_range=(0, 1)).fit_transform(s).ravel()


def series_metric_window(data: np.ndarray) -> int:
    """TSB-AD-M uses find_length_rank on channel 0, not a global window of 100.

    See benchmark_exp/Run_Detector_M.py:
        slidingWindow = find_length_rank(data[:,0].reshape(-1, 1), rank=1)
    """
    from TSB_AD.utils.slidingWindows import find_length_rank

    x = np.asarray(data, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    w = int(find_length_rank(x[:, 0].reshape(-1, 1), rank=1))
    return w if w > 0 else 100


def official_vus_pr(
    scores: np.ndarray,
    labels: np.ndarray,
    sliding_window: int | None = None,
    data: np.ndarray | None = None,
) -> dict[str, float]:
    from TSB_AD.evaluation.metrics import get_metrics

    if sliding_window is None:
        sliding_window = series_metric_window(data) if data is not None else 100
    scaled = _minmax(scores)
    y = np.asarray(labels, dtype=int).ravel()
    n = min(scaled.size, y.size)
    raw = get_metrics(scaled[:n], y[:n], slidingWindow=int(sliding_window))
    out = {str(k): float(v) if v is not None else float("nan") for k, v in raw.items()}
    out["metric_window"] = float(sliding_window)
    return out


def score_iforest(data: np.ndarray, seed: int = OFFICIAL_IFOREST_SEED) -> np.ndarray:
    from TSB_AD.models.IForest import IForest

    hp = MULTI_HP["IForest"]
    clf = IForest(
        slidingWindow=hp["slidingWindow"],
        n_estimators=hp["n_estimators"],
        max_features=hp["max_features"],
        random_state=int(seed),
        n_jobs=1,
    )
    clf.fit(np.asarray(data, dtype=float))
    return np.asarray(clf.decision_scores_, dtype=float).ravel()


def score_lof(data: np.ndarray) -> np.ndarray:
    from TSB_AD.model_wrapper import run_LOF

    hp = dict(MULTI_HP["LOF"])
    out = run_LOF(np.asarray(data, dtype=float), **hp)
    if not isinstance(out, np.ndarray):
        raise RuntimeError(f"TSB-AD LOF failed: {out}")
    return np.asarray(out, dtype=float).ravel()


def score_pca(data: np.ndarray) -> np.ndarray:
    from TSB_AD.model_wrapper import run_PCA

    hp = dict(MULTI_HP["PCA"])
    out = run_PCA(np.asarray(data, dtype=float), **hp)
    if not isinstance(out, np.ndarray):
        raise RuntimeError(f"TSB-AD PCA failed: {out}")
    return np.asarray(out, dtype=float).ravel()


def score_detector(name: str, data: np.ndarray, seed: int = OFFICIAL_IFOREST_SEED) -> np.ndarray:
    key = name.strip()
    if key == "IForest":
        return score_iforest(data, seed=seed)
    if key == "LOF":
        return score_lof(data)
    if key == "PCA":
        return score_pca(data)
    raise ValueError(f"Unsupported official-protocol detector: {name}")


def load_published_vus_pr(path: Path | None = None) -> pd.DataFrame:
    src = path or PUBLISHED_TABLE
    df = pd.read_csv(src)
    df.columns = [c.strip() for c in df.columns]
    df["file"] = df["file"].astype(str).str.strip()
    return df


def compare_to_published(
    ours: pd.DataFrame,
    published: pd.DataFrame | None = None,
    iforest_seed: int = OFFICIAL_IFOREST_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per-file and per-detector comparison against the TSB-AD-M VUS-PR table.

    IForest is compared at `iforest_seed` (default 0, the TSB-AD class default).
    LOF and PCA are treated as deterministic.
    """
    published = load_published_vus_pr() if published is None else published
    pub = published.set_index("file")
    rows = []
    work = ours.copy()
    if "file" not in work.columns and "dataset" in work.columns:
        work["file"] = work["dataset"].map(lambda s: s if str(s).endswith(".csv") else f"{s}.csv")
    for det in ["IForest", "LOF", "PCA"]:
        sub = work[work["detector"] == det]
        if det == "IForest" and "seed" in sub.columns:
            sub = sub[sub["seed"].astype(int) == int(iforest_seed)]
        for _, r in sub.iterrows():
            fname = str(r["file"]).strip()
            if fname not in pub.index or det not in pub.columns:
                continue
            if r.get("VUS-PR") is None or (isinstance(r["VUS-PR"], float) and np.isnan(r["VUS-PR"])):
                continue
            ours_v = float(r["VUS-PR"])
            pub_v = float(pub.loc[fname, det])
            rows.append(
                {
                    "file": fname,
                    "detector": det,
                    "ours_vus_pr": ours_v,
                    "published_vus_pr": pub_v,
                    "abs_error": abs(ours_v - pub_v),
                    "signed_error": ours_v - pub_v,
                }
            )
    per_file = pd.DataFrame(rows)
    summary_rows = []
    if not per_file.empty:
        for det, g in per_file.groupby("detector"):
            spearman = float("nan")
            if len(g) >= 3:
                from scipy.stats import spearmanr

                rho, _ = spearmanr(g["ours_vus_pr"], g["published_vus_pr"])
                spearman = float(rho)
            mae = float(g["abs_error"].mean())
            ok = bool(mae <= SANITY_MAE_WARN)
            if ok:
                note = "Close to published TSB-AD-M VUS-PR on this subset."
            elif det in {"IForest", "PCA"}:
                note = (
                    "Protocol matches on LOF. TSB-AD 1.5 IForest/PCA disagree "
                    "with the GitHub CSV. That CSV is the f2bf6b3 detectors "
                    "(confirmed on TSB-AD#97 / PR #100). Pre-684d383 replay "
                    "on 173 files: IForest MAE 1.39e-16; skip-window PCA MAE "
                    "0.0041. See docs/report.md §4.4."
                )
            else:
                note = "MAE above 0.08 — inspect protocol (HP, full-series eval, window)."
            summary_rows.append(
                {
                    "detector": det,
                    "n_series": int(len(g)),
                    "mean_ours": float(g["ours_vus_pr"].mean()),
                    "mean_published": float(g["published_vus_pr"].mean()),
                    "mae": mae,
                    "rmse": float(np.sqrt((g["signed_error"] ** 2).mean())),
                    "spearman": spearman,
                    "pipeline_ok": ok,
                    "note": note,
                }
            )
    return per_file, pd.DataFrame(summary_rows)


def run_official_eval(
    files: Iterable[Path],
    detectors: Iterable[str] = ("IForest", "LOF", "PCA"),
    seeds: Iterable[int] = (0, 42, 123),
    sliding_window: int | None = None,
    resume_csv: Path | None = None,
) -> pd.DataFrame:
    from telco_ad.data.loaders import load_tsb_file

    from tqdm import tqdm

    rows: list[dict[str, Any]] = []
    done: set[tuple[str, str, int]] = set()
    if resume_csv is not None and resume_csv.exists():
        prev = pd.read_csv(resume_csv)
        rows = prev.to_dict("records")
        for r in rows:
            done.add((str(r["file"]), str(r["detector"]), int(r["seed"])))
    det_list = list(detectors)
    seed_list = [int(s) for s in seeds]
    file_list = list(files)
    for path in tqdm(file_list, desc="TSB-AD-M official eval"):
        try:
            bundle = load_tsb_file(path)
            data = bundle.values
            labels = bundle.labels.max(axis=1) if bundle.labels.ndim > 1 else bundle.labels.ravel()
        except Exception as exc:  # noqa: BLE001 — keep the rest of a long eval
            rows.append(
                {
                    "file": path.name,
                    "dataset": path.stem,
                    "source": "error",
                    "n": None,
                    "n_features": None,
                    "metric_window": None,
                    "detector": "LOAD",
                    "seed": -1,
                    "VUS-PR": None,
                    "note": f"load failed: {exc}",
                    "protocol": "TSB-AD-M official (full series, Optimal_Multi HP)",
                }
            )
            if resume_csv is not None:
                pd.DataFrame(rows).to_csv(resume_csv, index=False)
            continue
        for det in det_list:
            run_seeds = seed_list if det == "IForest" else [OFFICIAL_IFOREST_SEED]
            for seed in run_seeds:
                if (path.name, det, int(seed)) in done:
                    continue
                try:
                    scores = score_detector(det, data, seed=seed)
                    metric_window = series_metric_window(data) if sliding_window is None else int(sliding_window)
                    metrics = official_vus_pr(scores, labels, sliding_window=metric_window)
                    row = {
                        "file": path.name,
                        "dataset": bundle.name,
                        "source": bundle.source,
                        "n": bundle.n_timesteps,
                        "n_features": bundle.n_features,
                        "metric_window": metric_window,
                        "detector": det,
                        "seed": int(seed),
                        "VUS-PR": metrics.get("VUS-PR"),
                        "AUC-PR": metrics.get("AUC-PR"),
                        "AUC-ROC": metrics.get("AUC-ROC"),
                        "Standard-F1": metrics.get("Standard-F1"),
                        "Affiliation-F": metrics.get("Affiliation-F"),
                        "protocol": "TSB-AD-M official (full series, Optimal_Multi HP)",
                    }
                except Exception as exc:  # noqa: BLE001
                    row = {
                        "file": path.name,
                        "dataset": bundle.name,
                        "source": bundle.source,
                        "n": bundle.n_timesteps,
                        "n_features": bundle.n_features,
                        "detector": det,
                        "seed": int(seed),
                        "VUS-PR": None,
                        "note": f"score failed: {exc}",
                        "protocol": "TSB-AD-M official (full series, Optimal_Multi HP)",
                    }
                rows.append(row)
                done.add((path.name, det, int(seed)))
                if resume_csv is not None:
                    pd.DataFrame(rows).to_csv(resume_csv, index=False)
    return pd.DataFrame(rows)


def summarize_seeds(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "seed" not in df.columns:
        return df
    keys = ["file", "dataset", "detector"]
    rows = []
    for key, g in df.groupby(keys, dropna=False):
        rec = dict(zip(keys, key))
        rec["n_seeds"] = int(g["seed"].nunique())
        rec["VUS-PR_mean"] = float(g["VUS-PR"].mean())
        rec["VUS-PR_median"] = float(g["VUS-PR"].median())
        rec["VUS-PR_std"] = float(g["VUS-PR"].std(ddof=1)) if len(g) > 1 else 0.0
        rec["AUC-PR_mean"] = float(g["AUC-PR"].mean())
        rec["n"] = int(g["n"].iloc[0])
        rec["n_features"] = int(g["n_features"].iloc[0])
        rec["protocol"] = str(g["protocol"].iloc[0])
        rows.append(rec)
    return pd.DataFrame(rows)


def summarize_distribution(df: pd.DataFrame, value_col: str = "VUS-PR") -> pd.DataFrame:
    """Overall mean, median, and quartiles. Complements per-series mean±std.

    A mean of per-file seed-std hides a single unstable series (e.g. SMAP).
    """
    if df.empty or value_col not in df.columns:
        return pd.DataFrame()
    values = pd.to_numeric(df[value_col], errors="coerce").dropna()
    if values.empty:
        return pd.DataFrame()
    per_file_std = float("nan")
    if "file" in df.columns or "dataset" in df.columns:
        key = "file" if "file" in df.columns else "dataset"
        if "seed" in df.columns:
            per_file_std = float(df.groupby(key)[value_col].std(ddof=1).max())
    return pd.DataFrame(
        [
            {
                "n_rows": int(len(values)),
                "n_series": int(df["dataset"].nunique()) if "dataset" in df.columns else int(df["file"].nunique()) if "file" in df.columns else int(len(values)),
                "mean": float(values.mean()),
                "median": float(values.median()),
                "q25": float(values.quantile(0.25)),
                "q75": float(values.quantile(0.75)),
                "min": float(values.min()),
                "max": float(values.max()),
                "max_per_series_seed_std": per_file_std,
            }
        ]
    )
