"""Paired Wilcoxon tests with Holm correction (our runs, not a ranking)."""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare, studentized_range, wilcoxon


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
                "hodges_lehmann_a-b": hodges_lehmann_paired(diff.to_numpy()) if n else float("nan"),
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


def hodges_lehmann_paired(diff: np.ndarray) -> float:
    """Paired Hodges–Lehmann: median of Walsh averages of a-b."""
    d = np.asarray(diff, dtype=float)
    d = d[np.isfinite(d)]
    n = int(d.size)
    if n == 0:
        return float("nan")
    if n == 1:
        return float(d[0])
    walsh = (d[:, None] + d[None, :]) / 2.0
    return float(np.median(walsh[np.triu_indices(n)]))


def average_ranks(wide: pd.DataFrame, higher_is_better: bool = True) -> pd.Series:
    """Mean rank across rows (rank 1 is best). Ties use average ranks."""
    ranks = wide.rank(axis=1, method="average", ascending=not higher_is_better)
    return ranks.mean(axis=0)


def friedman_nemenyi(
    wide: pd.DataFrame,
    alpha: float = 0.05,
) -> tuple[dict[str, float | int], pd.DataFrame]:
    """Friedman omnibus and Nemenyi critical-difference pairs (Demšar).

    Series (or sources) are treated as the blocking factor. That assumption is
    false when several rows come from one TSB-AD family; use source-level means
    for a smaller, more honest block.
    """
    work = wide.dropna(how="any")
    cols = [str(c) for c in work.columns]
    n = int(len(work))
    k = int(len(cols))
    summary: dict[str, float | int | str] = {"n": n, "k": k, "alpha": alpha}
    if n < 2 or k < 2:
        summary.update(
            friedman_chi2=float("nan"),
            friedman_p=float("nan"),
            cd=float("nan"),
        )
        return summary, pd.DataFrame()
    arrays = [work[c].to_numpy(dtype=float) for c in cols]
    chi2, p = friedmanchisquare(*arrays)
    ranks = average_ranks(work)
    q = float(studentized_range.ppf(1.0 - alpha, k, np.inf)) / float(np.sqrt(2.0))
    cd = q * float(np.sqrt(k * (k + 1) / (6.0 * n)))
    summary.update(
        friedman_chi2=float(chi2),
        friedman_p=float(p),
        q_alpha=q,
        cd=cd,
    )
    for c in cols:
        summary[f"avg_rank_{c}"] = float(ranks[c])
    rows = []
    for a, b in combinations(cols, 2):
        delta = abs(float(ranks[a]) - float(ranks[b]))
        rows.append(
            {
                "a": a,
                "b": b,
                "avg_rank_a": float(ranks[a]),
                "avg_rank_b": float(ranks[b]),
                "rank_diff": delta,
                "cd": cd,
                "nemenyi_sig_0.05": bool(delta > cd),
            }
        )
    return summary, pd.DataFrame(rows)
