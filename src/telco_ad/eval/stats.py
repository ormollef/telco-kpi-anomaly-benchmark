"""Paired Wilcoxon tests with Holm correction (our runs, not a ranking)."""
from __future__ import annotations

from itertools import combinations

import pandas as pd
from scipy.stats import wilcoxon


def holm_adjust(pvalues: list[float]) -> list[float]:
    n = len(pvalues)
    order = sorted(range(n), key=lambda i: pvalues[i])
    adjusted = [0.0] * n
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, pvalues[i] * (n - rank)))
        adjusted[i] = running
    return adjusted


def per_file_detector_means(
    eval_df: pd.DataFrame,
    value_col: str = "VUS-PR",
) -> pd.DataFrame:
    """One row per file; columns are detector means over seeds."""
    work = eval_df.dropna(subset=[value_col]).copy()
    means = (
        work.groupby(["file", "detector"], dropna=False)[value_col]
        .mean()
        .unstack("detector")
    )
    return means


def pairwise_wilcoxon_holm(
    wide: pd.DataFrame,
    detectors: list[str] | None = None,
    holm_pairs: list[tuple[str, str]] | None = None,
    family_label: str | None = None,
) -> pd.DataFrame:
    cols = list(detectors) if detectors is not None else [c for c in wide.columns]
    pairs = list(combinations(cols, 2))
    holm_set = (
        {frozenset(p) for p in holm_pairs}
        if holm_pairs is not None
        else {frozenset(p) for p in pairs}
    )
    if family_label is None:
        family_label = "{" + ",".join(cols) + "}"
    rows: list[dict] = []
    for a, b in pairs:
        paired = wide[[a, b]].dropna()
        diff = paired[a] - paired[b]
        n = int(len(paired))
        if n < 2 or (diff == 0).all():
            stat, p = float("nan"), float("nan")
        else:
            res = wilcoxon(diff, alternative="two-sided", zero_method="wilcox")
            stat, p = float(res.statistic), float(res.pvalue)
        in_family = frozenset((a, b)) in holm_set
        rows.append(
            {
                "a": a,
                "b": b,
                "n": n,
                "median_a-b": float(diff.median()) if n else float("nan"),
                "mean_a-b": float(diff.mean()) if n else float("nan"),
                "wilcoxon_stat": stat,
                "p": p,
                "a_wins": int((diff > 0).sum()),
                "b_wins": int((diff < 0).sum()),
                "ties": int((diff == 0).sum()),
                "holm_family": family_label if in_family else None,
                "p_raw": p,
            }
        )
    family_idx = [i for i, r in enumerate(rows) if r["holm_family"]]
    if family_idx:
        pvals = [rows[i]["p"] for i in family_idx]
        filled = [p if pd.notna(p) else 1.0 for p in pvals]
        adj = holm_adjust(filled)
        by_i = dict(zip(family_idx, adj))
    else:
        by_i = {}
    for i, r in enumerate(rows):
        if i in by_i and pd.notna(r["p"]):
            r["p_holm"] = by_i[i]
            r["reject_holm_0.05"] = bool(by_i[i] < 0.05)
        else:
            r["p_holm"] = float("nan")
            r["reject_holm_0.05"] = False
        del r["p_raw"]
    return pd.DataFrame(rows)
