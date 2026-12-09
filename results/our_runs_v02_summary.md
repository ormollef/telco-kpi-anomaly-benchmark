# Our runs on 173 of 180 TSB-AD-M Eval files (not a tagged release)

Not a method ranking. Compact MTAD-GAT uses Tuning HPs (window 64, GRU 64,
20 epochs) frozen before Eval. IForest is TSB-AD **1.5** (always
`Window.convert`), mean over seeds `{0,42,123}`. Seven series ≥50 MB were
skipped (`configs/tsb_ad_m_eval_v02_excluded.txt`). TELCO was not run.

## vs GitHub VUS-PR CSV (IForest seed 0)

| Detector | n | Mean ours | Mean published | MAE | Spearman | Check |
|----------|---|-----------|----------------|-----|----------|--------|
| LOF | 173 | 0.141 | 0.142 | **0.0052** | **0.989** | pass |
| IForest | 173 | 0.259 | 0.205 | 0.126 | 0.756 | fail under TSB-AD 1.5 |
| PCA | 173 | 0.431 | 0.314 | 0.159 | 0.843 | fail under TSB-AD 1.5 |

Same pattern as v0.1.1 on 26 files: LOF matches the CSV; IForest/PCA on the
1.5 path do not. Reconstruction of the CSV remains the pre-`684d383` replay
on the 26-file slice.

## Our-run VUS-PR (173 files)

| | Mean | Median | Q25 | Q75 |
|--|------|--------|-----|-----|
| IForest (1.5, seed mean) | 0.257 | 0.184 | 0.049 | 0.377 |
| LOF | 0.141 | 0.086 | 0.028 | 0.171 |
| PCA (1.5) | 0.431 | 0.340 | 0.097 | 0.772 |
| MTAD-GAT (compact) | 0.350 | 0.175 | 0.038 | 0.547 |

Per-series highest our-run score: PCA 80, MTAD-GAT 58, IForest 29, LOF 6.
Exathlon is easy for PCA (~0.97) and pulls that mean.

## Wilcoxon, Holm on the three MTAD-GAT pairs

`results/our_runs_v02_wilcoxon.csv`. n=173.

| Pair | median(MTAD−b) | p (raw) | p (Holm) | MTAD wins | b wins |
|------|----------------|---------|----------|-----------|--------|
| vs IForest (1.5) | +0.006 | 2.4×10⁻³ | **2.4×10⁻³** | 104 | 69 |
| vs LOF | +0.070 | 2.2×10⁻²¹ | **6.5×10⁻²¹** | 145 | 28 |
| vs PCA (1.5) | −0.003 | 1.1×10⁻³ | **2.2×10⁻³** | 82 | 91 |

Holm family is those three pairs only. Classical IForest/LOF/PCA pairs are
in `results/tsb_ad_m_eval_v02_wilcoxon.csv` (all three Holm-significant:
PCA > IForest > LOF in pairwise wins). This is still **our setup**: one HP
set, 20 epochs, 173/180 files, TSB-AD 1.5 IForest, not the GitHub IForest
column.
