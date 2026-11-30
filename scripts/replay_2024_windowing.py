#!/usr/bin/env python3
"""Replay the 2024 TSB-AD IForest/PCA windowing rule on the 26-file Eval subset.

TSB-AD 1.5 (after commit 684d383, 2025-01-17) always calls
`Window(window=slidingWindow).convert(X)` inside IForest and PCA, including
on multivariate series. Commit be4f095 (2024-07-19) windowed only when
`n_features == 1`. The published `multi_mergedTable_VUS-PR.csv` predates
that change.

This script does **not** check out the 2024 package. It monkeypatches
`Window.convert` to the identity on multivariate input, then scores with
the same Optimal_Multi HPs and `find_length_rank` metric window as
`telco_ad.eval.tsb_protocol`. Existing tables:

  results/sklearn_snapshot/iforest_be4f095_windowing.csv
  results/sklearn_snapshot/pca_be4f095_windowing.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import numpy as np
import pandas as pd

from telco_ad.eval.tsb_protocol import (
    MULTI_HP,
    official_vus_pr,
    load_eval_filenames,
    load_published_vus_pr,
)
from telco_ad.paths import RAW_DIR, RESULTS_DIR


def _patch_multivariate_window_to_identity() -> None:
    """be4f095: Window.convert only if n_features == 1."""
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


def _score(name: str, data: np.ndarray) -> np.ndarray:
    from telco_ad.eval.tsb_protocol import score_iforest, score_pca

    if name == "IForest":
        return score_iforest(data, seed=0)
    if name == "PCA":
        return score_pca(data)
    raise ValueError(name)


def main() -> int:
    _patch_multivariate_window_to_identity()
    names = load_eval_filenames()
    pub = load_published_vus_pr().set_index("file")
    out_dir = RESULTS_DIR / "sklearn_snapshot"
    out_dir.mkdir(parents=True, exist_ok=True)

    for det in ("IForest", "PCA"):
        rows = []
        for name in names:
            path = RAW_DIR / "tsb-ad-m" / name
            if not path.exists():
                print(f"missing {name}", file=sys.stderr)
                continue
            df = pd.read_csv(path)
            data = df.iloc[:, :-1].to_numpy(dtype=float)
            labels = df.iloc[:, -1].to_numpy()
            scores = _score(det, data)
            metrics = official_vus_pr(scores, labels, data=data)
            ours = float(metrics["VUS-PR"])
            published = float(pub.loc[name, det])
            ae = abs(ours - published)
            rows.append({"file": name, "ours": ours, "published": published, "abs": ae})
            print(f"{det} {name} ours={ours:.4f} pub={published:.4f} ae={ae:.4f}")
        table = pd.DataFrame(rows)
        mae = float(table["abs"].mean())
        rho = float(table["ours"].corr(table["published"], method="spearman"))
        dest = out_dir / f"{det.lower()}_be4f095_windowing.csv"
        table.to_csv(dest, index=False)
        print(f"MAE {mae} n {len(table)} spearman {rho} -> {dest}")
        print(f"MULTI_HP[{det}] = {MULTI_HP[det]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
