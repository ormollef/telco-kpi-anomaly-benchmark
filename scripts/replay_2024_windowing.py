#!/usr/bin/env python3
"""Replay pre-684d383 TSB-AD IForest/PCA behaviour.

TSB-AD 1.5 (after commit 684d383, 2025-01-17) always calls
`Window(window=slidingWindow).convert(X)` inside IForest and PCA.

Before that commit, `run_IForest` / `run_PCA` passed `sub=False`, so
`Window.convert` did not run on multivariate input. IForest at f2bf6b3
(2024-11-06, the commit that froze Optimal_Multi to n_estimators=25 /
max_features=0.8) also applied `zscore(X, axis=1, ddof=1)`.

Default: skip multivariate Window.convert (PCA reconstruction) on the
26-file v0.1.1 subset.

`--iforest-zscore`: skip window and apply that zscore (IForest reconstruction).
`--both`: IForest zscore then PCA skip-window.
`--eval-list configs/tsb_ad_m_eval_v02.txt`: the 173-file log. Writes `*_v02.csv`
and does not overwrite the 26-file snapshot tables. Resume is on by default.

Tables (26-file default):
  results/sklearn_snapshot/iforest_be4f095_windowing.csv      skip-window, no zscore
  results/sklearn_snapshot/pca_be4f095_windowing.csv
  results/sklearn_snapshot/iforest_f2bf6b3_nowindow_zscore.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.utils import check_array

from telco_ad.eval.tsb_protocol import (
    MULTI_HP,
    official_vus_pr,
    load_eval_filenames,
    load_published_vus_pr,
    score_pca,
    tsb_dataset_family,
)
from telco_ad.paths import RAW_DIR, RESULTS_DIR


def _patch_multivariate_window_to_identity() -> None:
    import TSB_AD.models.feature as feature

    original = feature.Window.convert

    def convert(self, X):  # type: ignore[no-untyped-def]
        arr = np.asarray(X)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        if arr.shape[1] == 1:
            return original(self, arr)
        return arr

    feature.Window.convert = convert  # type: ignore[method-assign]


def _iforest_f2bf6b3(data: np.ndarray, seed: int = 0) -> np.ndarray:
    from TSB_AD.utils.utility import invert_order, zscore

    hp = MULTI_HP["IForest"]
    Xw = zscore(check_array(np.asarray(data, dtype=float)), axis=1, ddof=1)
    clf = IsolationForest(
        n_estimators=hp["n_estimators"],
        max_features=hp["max_features"],
        n_jobs=1,
        random_state=int(seed),
    )
    clf.fit(Xw)
    return invert_order(clf.decision_function(Xw))


def _load_done(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    prev = pd.read_csv(path)
    if prev.empty or "file" not in prev.columns:
        return {}
    return {str(r["file"]): r.to_dict() for _, r in prev.iterrows()}


def _write_table(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)


def _run_job(
    det: str,
    fn,
    names: list[str],
    pub: pd.DataFrame,
    dest: Path,
    needs_window_patch: bool,
) -> pd.DataFrame:
    from telco_ad.data.loaders import load_tsb_file

    if needs_window_patch:
        _patch_multivariate_window_to_identity()
    done = _load_done(dest)
    rows = [done[k] for k in names if k in done]
    pending = [n for n in names if n not in done]
    print(f"{det}: {len(rows)} already in {dest.name}, {len(pending)} left", flush=True)
    for name in pending:
        published = float(pub.loc[name, det])
        try:
            bundle = load_tsb_file(RAW_DIR / "tsb-ad-m" / name)
            data = np.asarray(bundle.values, dtype=float)
            labels = bundle.labels.max(axis=1) if bundle.labels.ndim > 1 else bundle.labels.ravel()
            scores = fn(data) if det == "PCA" else fn(data, seed=0)
            ours = float(official_vus_pr(scores, labels, data=data)["VUS-PR"])
            ae = abs(ours - published)
            note = ""
        except Exception as exc:  # noqa: BLE001 — keep the rest of a long replay
            ours, ae, note = float("nan"), float("nan"), f"{type(exc).__name__}: {exc}"
        row = {
            "file": name,
            "source": tsb_dataset_family(name),
            "ours": ours,
            "published": published,
            "abs": ae,
            "note": note,
        }
        rows.append(row)
        _write_table(dest, rows)
        print(
            f"{det} {name} ours={ours:.4f} pub={published:.4f} ae={ae:.4e} {note}".rstrip(),
            flush=True,
        )
    table = pd.DataFrame(rows)
    if not table.empty:
        mae = float(table["abs"].mean())
        rho = float(table["ours"].corr(table["published"], method="spearman"))
        print(f"MAE {mae} n {len(table)} spearman {rho} -> {dest}", flush=True)
    return table


def _default_dest(stem: str, suffix: str) -> Path:
    return RESULTS_DIR / "sklearn_snapshot" / f"{stem}{suffix}.csv"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--iforest-zscore",
        action="store_true",
        help="IForest: no Window.convert, zscore axis=1 ddof=1 (f2bf6b3)",
    )
    parser.add_argument(
        "--both",
        action="store_true",
        help="IForest (zscore, no window) then PCA (no window). Does not overwrite 26-file tables when --eval-list is set.",
    )
    parser.add_argument(
        "--eval-list",
        type=Path,
        default=None,
        help="Filename list (default: configs/tsb_ad_m_eval_subset.txt).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output CSV for a single job. Ignored with --both.",
    )
    args = parser.parse_args()
    eval_list = args.eval_list
    names = load_eval_filenames(eval_list)
    pub = load_published_vus_pr().set_index("file")
    suffix = "_v02" if eval_list is not None and "v02" in eval_list.name else ""

    jobs: list[tuple[str, object, Path, bool]] = []
    if args.both:
        jobs = [
            ("IForest", _iforest_f2bf6b3, _default_dest("iforest_f2bf6b3_nowindow_zscore", suffix), False),
            ("PCA", score_pca, _default_dest("pca_be4f095_windowing", suffix), True),
        ]
    elif args.iforest_zscore:
        dest = args.out or _default_dest("iforest_f2bf6b3_nowindow_zscore", suffix)
        jobs = [("IForest", _iforest_f2bf6b3, dest, False)]
    else:
        dest = args.out or _default_dest("pca_be4f095_windowing", suffix)
        jobs = [("PCA", score_pca, dest, True)]

    for det, fn, dest, patch in jobs:
        _run_job(det, fn, names, pub, dest, needs_window_patch=patch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
