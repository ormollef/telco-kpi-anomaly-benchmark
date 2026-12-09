# Achievement journal

Dates, commits, and numbers for letters. Do not reconstruct these from memory.

Authors and committers after the rewrite: Aleksei Zhizhkov
`<64593425+ormollef@users.noreply.github.com>`. ORCID
https://orcid.org/0009-0009-3018-2486. Tag `v0.1.0` is not published.

| Date | Git | What |
|------|-----|------|
| 2026-11-30 | `9234784` | Initial pipeline |
| 2026-11-30 | `9efff8a` | Freeze while IForest residual still open (unpublished; do not tag) |
| 2026-11-30 | `cd89738` | Replay consistent with GitHub CSV on 26 files |
| 2026-12-07 | tag `v0.1.1` | Wording: 26 of 180 scored; remaining 154 not scored |
| TSB-AD | `f2bf6b3` 2024-11-06 | Optimal_Multi → n_estimators=25, max_features=0.8; IForest zscore axis=1 |
| TSB-AD | `684d383` 2025-01-17 | Always `Window.convert` on multivariate IForest/PCA |

Repo URL: https://github.com/ormollef/telco-kpi-anomaly-benchmark  
Publication date: 2026-12-07  
Software DOI: [10.5281/zenodo.24918581](https://doi.org/10.5281/zenodo.24918581)  
Concept DOI: [10.5281/zenodo.24918580](https://doi.org/10.5281/zenodo.24918580)  
GitHub Release: https://github.com/ormollef/telco-kpi-anomaly-benchmark/releases/tag/v0.1.1  
Zenodo: https://zenodo.org/records/24918581  
TSB-AD issue: https://github.com/thedatumorg/TSB-AD/issues/97

## Protocol

| Item | Number |
|------|--------|
| Scored (v0.1.1) | **26 of 180** TSB-AD-M Eval (14 MSL, 8 SMAP, 4 TAO) |
| Not scored in v0.1.1 | remaining **154** Eval series |
| v0.2 list | **173 of 180** (`configs/tsb_ad_m_eval_v02.txt`); full 180 not a goal |
| Excluded as too large (≥50 MB in the zip) | CreditCard `137` 148 MB; SWaT `172` 108 MB; PSM `115` 101 MB; CATSv2 `142` 92 MB, `143` 53 MB, `139` 51 MB, `141` 51 MB. List: `configs/tsb_ad_m_eval_v02_excluded.txt` |
| TELCO | not downloaded (DataPort login + paid subscription) |
| Compact MTAD-GAT on 173 files | **done** 2026-12-09 (173×3, 20 epochs; `results/neural_eval_v02.csv`) |
| v0.2 IForest/LOF/PCA | **173/173** 2026-12-09 01:06; LOF vs CSV MAE **0.0052**, Spearman **0.989** |
| v0.2 our-run means (seed-mean IForest) | IForest 0.257, LOF 0.141, PCA 0.431, MTAD-GAT 0.350 (median 0.175) |
| LOF vs GitHub CSV | MAE **0.013**, Spearman **0.986** |
| IForest TSB-AD 1.5 vs CSV, seed 0 | MAE 0.278565 |
| PCA TSB-AD 1.5 vs CSV | MAE 0.184726 → skip-window **0.0049** |
| IForest ≤2024 replay (sklearn 1.9.1, numpy 1.26.4) | MAE **1.35×10⁻¹⁶** on 26 scored files |
| sklearn 1.3.2 vs 1.9.1 (1.5 path) | IForest VUS-PR identical to 1e-16 |

## Compact MTAD-GAT (not a ranking)

78 runs (26×3, 20 epochs). Mean 0.404, median 0.214.  
Wilcoxon vs IForest 1.5: p=0.58 (Holm **0.71**); vs PCA: p=0.35 (Holm **0.71**); vs LOF: p=6.2×10⁻⁶ (Holm **1.9×10⁻⁵**).
