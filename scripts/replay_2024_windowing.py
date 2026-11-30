#!/usr/bin/env python3
"""Replay pre-684d383 TSB-AD IForest/PCA behaviour on the 26-file Eval subset.

TSB-AD 1.5 (after commit 684d383, 2025-01-17) always calls
`Window(window=slidingWindow).convert(X)` inside IForest and PCA.

Before that commit, `run_IForest` / `run_PCA` passed `sub=False`, so
`Window.convert` did not run on multivariate input. IForest at f2bf6b3
(2024-11-06, the commit that froze Optimal_Multi to n_estimators=25 /
max_features=0.8) also applied `zscore(X, axis=1, ddof=1)`.

Default: skip multivariate Window.convert (PCA reconstruction).
`--iforest-zscore`: skip window and apply that zscore (IForest reconstruction).

Tables:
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--iforest-zscore",
        action="store_true",
        help="IForest: no Window.convert, zscore axis=1 ddof=1 (f2bf6b3)",
    )
    args = parser.parse_args()
    names = load_eval_filenames()
    pub = load_published_vus_pr().set_index("file")
    out_dir = RESULTS_DIR / "sklearn_snapshot"
    out_dir.mkdir(parents=True, exist_ok=True)

    from telco_ad.data.loaders import load_tsb_file

    if args.iforest_zscore:
        jobs = [("IForest", _iforest_f2bf6b3, "iforest_f2bf6b3_nowindow_zscore.csv")]
    else:
        _patch_multivariate_window_to_identity()
        jobs = [("PCA", score_pca, "pca_be4f095_windowing.csv")]

    for det, fn, fname in jobs:
        rows = []
        for name in names:
            bundle = load_tsb_file(RAW_DIR / "tsb-ad-m" / name)
            data = np.asarray(bundle.values, dtype=float)
            labels = bundle.labels.max(axis=1) if bundle.labels.ndim > 1 else bundle.labels.ravel()
            scores = fn(data) if det == "PCA" else fn(data, seed=0)
            ours = float(official_vus_pr(scores, labels, data=data)["VUS-PR"])
            published = float(pub.loc[name, det])
            ae = abs(ours - published)
            rows.append({"file": name, "ours": ours, "published": published, "abs": ae})
            print(f"{det} {name} ours={ours:.4f} pub={published:.4f} ae={ae:.4f}")
        table = pd.DataFrame(rows)
        mae = float(table["abs"].mean())
        rho = float(table["ours"].corr(table["published"], method="spearman"))
        dest = out_dir / fname
        table.to_csv(dest, index=False)
        print(f"MAE {mae} n {len(table)} spearman {rho} -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
