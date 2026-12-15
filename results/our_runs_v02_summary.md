# Our runs on 173 of 180 TSB-AD-M Eval files (v0.2.0)

Not a method ranking. Compact MTAD-GAT uses Tuning HPs (window 64, GRU 64,
20 epochs) frozen before Eval. IForest is **PyPI TSB-AD==1.5** (always
`Window.convert`), mean over seeds `{0,42,123}`. Seven series ≥50 MB were
skipped (`configs/tsb_ad_m_eval_v02_excluded.txt`). TELCO was not run.

## Coverage by source

173/180 is not a uniform subsample. CreditCard and PSM are missing entirely;
CATSv2 keeps 1 of 5. Table: `results/eval_v02_coverage_by_source.md`.

## vs GitHub VUS-PR CSV (IForest seed 0, PyPI TSB-AD==1.5 path)

| Detector | n | Mean ours | Mean published | MAE | Spearman | Check |
|----------|---|-----------|----------------|-----|----------|--------|
| LOF | 173 | 0.141 | 0.142 | **0.0052** | **0.989** | pass |
| IForest | 173 | 0.259 | 0.205 | 0.126 | 0.756 | fail under PyPI TSB-AD==1.5 |
| PCA | 173 | 0.431 | 0.314 | 0.159 | 0.843 | fail under PyPI TSB-AD==1.5 |

Same pattern as v0.1.1 on 26 files: LOF matches the CSV; IForest/PCA on the
1.5 path do not. Replay vs CSV: see `results/replay_2024_v02_vs_published.md`.

## Our-run VUS-PR — overall mean is secondary

Per-source mean and median: `results/our_runs_v02_by_source.md`.
Exathlon (n=25, PCA mean ~0.97) pulls the unweighted PCA mean.

| | Mean | Median | Q25 | Q75 |
|--|------|--------|-----|-----|
| IForest (1.5, seed mean) | 0.257 | 0.184 | 0.049 | 0.377 |
| LOF | 0.141 | 0.086 | 0.028 | 0.171 |
| PCA (1.5) | 0.431 | 0.340 | 0.097 | 0.772 |
| MTAD-GAT (compact) | 0.350 | 0.175 | 0.038 | 0.547 |

Per-series highest our-run score: PCA 80, MTAD-GAT 58, IForest 29, LOF 6.

## Pairwise tests (six Wilcoxon tests, two Holm families of three)

Family 1: `{IForest, LOF, PCA}`. Family 2: MTAD-GAT vs each of those three.
Total Wilcoxon comparisons: **6**. Friedman–Nemenyi on four
detectors is extra (`results/our_runs_v02_friedman.md`).

n=173 series are not independent (15 sources). Wilcoxon and series-level
Friedman treat them as independent and overstate significance. Source-level
Friedman uses 15 family means. Effect size is the paired median and
Hodges–Lehmann of a−b; a p of 10⁻³ with median difference 0.006 is a small
stable shift, not a method ranking.

Compact MTAD-GAT vs PyPI TSB-AD==1.5 IForest/PCA still uses one HP set from a
small Tuning subset and 20 epochs.
