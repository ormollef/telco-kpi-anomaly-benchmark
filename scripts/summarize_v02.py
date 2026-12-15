#!/usr/bin/env python3
"""Source tables, coverage, effect sizes, Friedman–Nemenyi for the v0.2 log.

Does not overwrite v0.1.1 tables. Replay MAE is included only when the
173-file snapshot CSVs exist.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd

from telco_ad.eval.stats import (
    friedman_nemenyi,
    pairwise_wilcoxon_holm,
)
from telco_ad.eval.tsb_protocol import load_named_list, tsb_dataset_family
from telco_ad.paths import CONFIG_DIR, RESULTS_DIR


DETECTORS = ["IForest", "LOF", "PCA", "MTAD-GAT"]
MTAD_PAIRS = [("MTAD-GAT", "IForest"), ("MTAD-GAT", "LOF"), ("MTAD-GAT", "PCA")]


def _md_table(df: pd.DataFrame, float_fmt: str = "{:.4f}") -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in df.iterrows():
        cells = []
        for c in df.columns:
            v = row[c]
            if isinstance(v, float):
                cells.append("" if pd.isna(v) else float_fmt.format(v))
            else:
                cells.append("" if pd.isna(v) else str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _write(path: Path, title: str, df: pd.DataFrame, note: str = "", float_fmt: str = "{:.4f}") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path.with_suffix(".csv"), index=False)
    body = [f"# {title}", "", _md_table(df, float_fmt=float_fmt), ""]
    if note:
        body.extend([note, ""])
    path.write_text("\n".join(body))


def coverage() -> pd.DataFrame:
    run = load_named_list(CONFIG_DIR / "tsb_ad_m_eval_v02.txt")
    exc = load_named_list(CONFIG_DIR / "tsb_ad_m_eval_v02_excluded.txt")
    all_names = sorted(set(run) | set(exc), key=lambda n: (tsb_dataset_family(n), n))
    rows = []
    families = sorted({tsb_dataset_family(n) for n in all_names})
    for fam in families:
        n_all = [n for n in all_names if tsb_dataset_family(n) == fam]
        n_run = [n for n in n_all if n in run]
        n_exc = [n for n in n_all if n in set(exc)]
        rows.append(
            {
                "source": fam,
                "n_total": len(n_all),
                "n_run": len(n_run),
                "n_excluded": len(n_exc),
            }
        )
    out = pd.DataFrame(rows)
    totals = pd.DataFrame(
        [
            {
                "source": "ALL",
                "n_total": int(out["n_total"].sum()),
                "n_run": int(out["n_run"].sum()),
                "n_excluded": int(out["n_excluded"].sum()),
            }
        ]
    )
    return pd.concat([out, totals], ignore_index=True)


def by_source(wide: pd.DataFrame) -> pd.DataFrame:
    work = wide.copy()
    work["source"] = work.index.map(tsb_dataset_family)
    rows = []
    for src, g in work.groupby("source"):
        rec = {"source": src, "n": int(len(g))}
        for d in DETECTORS:
            if d in g.columns:
                rec[f"{d}_mean"] = float(g[d].mean())
                rec[f"{d}_median"] = float(g[d].median())
        rows.append(rec)
    out = pd.DataFrame(rows).sort_values("n", ascending=False)
    overall = {"source": "ALL (unweighted mean of series)", "n": int(len(work))}
    for d in DETECTORS:
        if d in work.columns:
            overall[f"{d}_mean"] = float(work[d].mean())
            overall[f"{d}_median"] = float(work[d].median())
    return pd.concat([out, pd.DataFrame([overall])], ignore_index=True)


def replay_summary() -> pd.DataFrame | None:
    snap = RESULTS_DIR / "sklearn_snapshot"
    files = [
        ("IForest", snap / "iforest_f2bf6b3_nowindow_zscore_v02.csv"),
        ("PCA", snap / "pca_be4f095_windowing_v02.csv"),
    ]
    rows = []
    for det, path in files:
        if not path.exists():
            continue
        df = pd.read_csv(path)
        if df.empty or "abs" not in df.columns:
            continue
        rows.append(
            {
                "detector": det,
                "n": int(len(df)),
                "mae": float(df["abs"].mean()),
                "max_abs": float(df["abs"].max()),
                "spearman": float(df["ours"].corr(df["published"], method="spearman")),
                "n_ae_lt_1e_12": int((df["abs"] < 1e-12).sum()),
            }
        )
    return pd.DataFrame(rows) if rows else None


def main() -> int:
    wide = pd.read_csv(RESULTS_DIR / "our_runs_v02_per_series.csv").set_index("file")
    wide = wide[DETECTORS]
    cov = coverage()
    src = by_source(wide)
    _write(
        RESULTS_DIR / "eval_v02_coverage_by_source.md",
        "TSB-AD-M Eval coverage by source (180 files; 7 excluded ≥50 MB)",
        cov,
        note="CreditCard and PSM are entirely excluded. CATSv2 keeps 1 of 5 series.",
        float_fmt="{}",
    )
    _write(
        RESULTS_DIR / "our_runs_v02_by_source.md",
        "Our-run VUS-PR by source (not a ranking; overall mean is secondary)",
        src,
        note="Exathlon pulls the unweighted PCA mean. Per-source median is the more stable summary.",
    )

    class_w = pairwise_wilcoxon_holm(
        wide[DETECTORS[:3]],
        detectors=DETECTORS[:3],
        family_label="{IForest,LOF,PCA}",
    )
    mtad_w = pairwise_wilcoxon_holm(
        wide,
        detectors=DETECTORS,
        holm_pairs=MTAD_PAIRS,
        family_label="MTAD-GAT vs {IForest,LOF,PCA}",
    )
    class_w.to_csv(RESULTS_DIR / "tsb_ad_m_eval_v02_wilcoxon.csv", index=False)
    mtad_w.to_csv(RESULTS_DIR / "our_runs_v02_wilcoxon.csv", index=False)
    (RESULTS_DIR / "tsb_ad_m_eval_v02_wilcoxon.md").write_text(
        "# PyPI TSB-AD==1.5 IForest/LOF/PCA on 173 Eval files — Wilcoxon + Holm\n\n"
        "Six pairwise Wilcoxon tests were run in two Holm families of three. "
        "This table is family 1. Effect size is median(a−b) and Hodges–Lehmann; "
        "p-values are not a method ranking. Series are not independent.\n\n"
        + _md_table(class_w)
        + "\n"
    )
    (RESULTS_DIR / "our_runs_v02_wilcoxon.md").write_text(
        "# Our runs 173 files — Wilcoxon (Holm on MTAD-GAT pairs only; not a ranking)\n\n"
        "Family 2 of the six pairwise tests. Median and Hodges–Lehmann sit next to p. "
        "n=173 series from 15 sources; Wilcoxon treats them as independent.\n\n"
        + _md_table(mtad_w)
        + "\n"
    )

    series_sum, series_pairs = friedman_nemenyi(wide)
    source_means = (
        wide.assign(source=wide.index.map(tsb_dataset_family))
        .groupby("source")[DETECTORS]
        .mean()
    )
    src_sum, src_pairs = friedman_nemenyi(source_means)
    friedman_rows = pd.DataFrame(
        [
            {"level": "series (independence overstated)", **series_sum},
            {"level": "source means (n=15 families)", **src_sum},
        ]
    )
    friedman_rows.to_csv(RESULTS_DIR / "our_runs_v02_friedman.csv", index=False)
    series_pairs.insert(0, "level", "series")
    src_pairs.insert(0, "level", "source")
    pairs = pd.concat([series_pairs, src_pairs], ignore_index=True)
    pairs.to_csv(RESULTS_DIR / "our_runs_v02_nemenyi.csv", index=False)
    (RESULTS_DIR / "our_runs_v02_friedman.md").write_text(
        "# Friedman and Nemenyi CD (our runs, not a ranking)\n\n"
        "Rank 1 is highest VUS-PR. Nemenyi CD at α=0.05. Series-level n=173 "
        "overstates significance because families share structure. Source-level "
        "uses the mean of each family (15 sources scored).\n\n"
        + _md_table(friedman_rows)
        + "\n\n## Pairwise |R_i − R_j| vs CD\n\n"
        + _md_table(pairs)
        + "\n"
    )

    replay = replay_summary()
    replay_complete = (
        replay is not None
        and set(replay["detector"]) >= {"IForest", "PCA"}
        and bool((replay["n"] == 173).all())
    )
    if replay_complete:
        _write(
            RESULTS_DIR / "replay_2024_v02_vs_published.md",
            "Pre-684d383 replay vs GitHub CSV on the 173-file list",
            replay,
            note="IForest: no Window.convert, zscore axis=1. PCA: no Window.convert.",
            float_fmt="{:.6g}",
        )

    n_comparisons = 6
    summary = RESULTS_DIR / "our_runs_v02_summary.md"
    replay_line = (
        "Replay vs CSV: see `results/replay_2024_v02_vs_published.md`."
        if replay_complete
        else "Pre-684d383 replay on these 173 files is not finished; no new cause claim until it is."
    )
    summary.write_text(
        "\n".join(
            [
                "# Our runs on 173 of 180 TSB-AD-M Eval files (v0.2.0)",
                "",
                "Not a method ranking. Compact MTAD-GAT uses Tuning HPs (window 64, GRU 64,",
                "20 epochs) frozen before Eval. IForest is **PyPI TSB-AD==1.5** (always",
                "`Window.convert`), mean over seeds `{0,42,123}`. Seven series ≥50 MB were",
                "skipped (`configs/tsb_ad_m_eval_v02_excluded.txt`). TELCO was not run.",
                "",
                "## Coverage by source",
                "",
                "173/180 is not a uniform subsample. CreditCard and PSM are missing entirely;",
                "CATSv2 keeps 1 of 5. Table: `results/eval_v02_coverage_by_source.md`.",
                "",
                "## vs GitHub VUS-PR CSV (IForest seed 0, PyPI TSB-AD==1.5 path)",
                "",
                "| Detector | n | Mean ours | Mean published | MAE | Spearman | Check |",
                "|----------|---|-----------|----------------|-----|----------|--------|",
                "| LOF | 173 | 0.141 | 0.142 | **0.0052** | **0.989** | pass |",
                "| IForest | 173 | 0.259 | 0.205 | 0.126 | 0.756 | fail under PyPI TSB-AD==1.5 |",
                "| PCA | 173 | 0.431 | 0.314 | 0.159 | 0.843 | fail under PyPI TSB-AD==1.5 |",
                "",
                "Same pattern as v0.1.1 on 26 files: LOF matches the CSV; IForest/PCA on the",
                "1.5 path do not. " + replay_line,
                "",
                "## Our-run VUS-PR — overall mean is secondary",
                "",
                "Per-source mean and median: `results/our_runs_v02_by_source.md`.",
                "Exathlon (n=25, PCA mean ~0.97) pulls the unweighted PCA mean.",
                "",
                "| | Mean | Median | Q25 | Q75 |",
                "|--|------|--------|-----|-----|",
                "| IForest (1.5, seed mean) | 0.257 | 0.184 | 0.049 | 0.377 |",
                "| LOF | 0.141 | 0.086 | 0.028 | 0.171 |",
                "| PCA (1.5) | 0.431 | 0.340 | 0.097 | 0.772 |",
                "| MTAD-GAT (compact) | 0.350 | 0.175 | 0.038 | 0.547 |",
                "",
                "Per-series highest our-run score: PCA 80, MTAD-GAT 58, IForest 29, LOF 6.",
                "",
                "## Pairwise tests (six Wilcoxon tests, two Holm families of three)",
                "",
                "Family 1: `{IForest, LOF, PCA}`. Family 2: MTAD-GAT vs each of those three.",
                f"Total Wilcoxon comparisons: **{n_comparisons}**. Friedman–Nemenyi on four",
                "detectors is extra (`results/our_runs_v02_friedman.md`).",
                "",
                "n=173 series are not independent (15 sources). Wilcoxon and series-level",
                "Friedman treat them as independent and overstate significance. Source-level",
                "Friedman uses 15 family means. Effect size is the paired median and",
                "Hodges–Lehmann of a−b; a p of 10⁻³ with median difference 0.006 is a small",
                "stable shift, not a method ranking.",
                "",
                "Compact MTAD-GAT vs PyPI TSB-AD==1.5 IForest/PCA still uses one HP set from a",
                "small Tuning subset and 20 epochs.",
                "",
            ]
        )
    )
    print(cov.to_string(index=False))
    print()
    print(src.to_string(index=False))
    print()
    print(friedman_rows.to_string(index=False))
    if replay is not None:
        print()
        print(replay.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
