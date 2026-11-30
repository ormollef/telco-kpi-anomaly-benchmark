# Achievement journal

Dates, commits, and numbers for letters. Do not reconstruct these from memory.

Repository: `telco-kpi-anomaly-benchmark`. No GitHub remote at the time of
these tags. **Do not mint a DOI from `v0.1.0`.** Deposit **`v0.1.1`**.

| Date | Git | What |
|------|-----|------|
| 2026-11-30 | `a68a30a` | Initial pipeline |
| 2026-11-30 | `163a68e`, tag `v0.1.0` | Freeze while IForest residual still open — superseded |
| 2026-11-30 | tag `v0.1.1` (this round) | §4.4/§6 wording; replay consistent with GitHub CSV on 26 files |
| TSB-AD | `f2bf6b3` 2024-11-06 | Optimal_Multi → n_estimators=25, max_features=0.8; IForest zscore axis=1 |
| TSB-AD | `684d383` 2025-01-17 | Always `Window.convert` on multivariate IForest/PCA |

Repo publication date: *fill in after GitHub push.*  
TSB-AD issue/discussion URL: *fill in after opening `docs/tsb_ad_question.md`.*

## Protocol

| Item | Number |
|------|--------|
| Slice | **26 of 180** TSB-AD-M Eval (14 MSL, 8 SMAP, 4 TAO) |
| LOF vs GitHub CSV | MAE **0.013**, Spearman **0.986** |
| IForest TSB-AD 1.5 vs CSV, seed 0 | MAE 0.278565 |
| PCA TSB-AD 1.5 vs CSV | MAE 0.184726 → skip-window **0.0049** |
| IForest ≤2024 replay (no window, zscore axis=1, sklearn 1.9.1, numpy 1.26.4) | MAE **1.35×10⁻¹⁶**, Spearman 1.0 on 26 files |
| sklearn 1.3.2 vs 1.9.1 (1.5 path) | IForest VUS-PR identical to 1e-16 |

## Compact MTAD-GAT (not a ranking)

78 runs (26×3, 20 epochs). Mean 0.404, median 0.214.  
Wilcoxon vs IForest 1.5: p=0.58 (Holm **0.71**); vs PCA: p=0.35 (Holm **0.71**); vs LOF: p=6.2×10⁻⁶ (Holm **1.9×10⁻⁵**).
