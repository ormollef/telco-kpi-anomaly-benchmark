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
| TSB-AD | `35ba9c3` | `multi_mergedTable_VUS-PR.csv` uploaded (baselines not regenerated later) |
| TSB-AD | `684d383` 2025-01-17 | Always `Window.convert` on multivariate IForest/PCA |
| TSB-AD | `6342f12` | zscore added to PCA (PyPI TSB-AD==1.5 with `684d383`) |
| TSB-AD | `9179dee` / PR #79 | multivariate zscore axis=1,ddof=1 → axis=0,ddof=0 |
| 2026-12-07 | [TSB-AD#97](https://github.com/thedatumorg/TSB-AD/issues/97) opened | Question on multivariate IForest/PCA columns; 26-file PyPI TSB-AD==1.5 numbers |
| 2026-12-09 | eval v02 | 173/180 IForest/LOF/PCA (01:06) and compact MTAD-GAT (12:13); LOF vs CSV MAE 0.0052 |
| 2026-12-10 | [TSB-AD#97 comment](https://github.com/thedatumorg/TSB-AD/issues/97#issuecomment-7598610226) | zibranxo: CSV = `f2bf6b3`; table not regenerated. Screenshot: `docs/screenshots/tsb_ad_issue97_comment.png` |
| 2026-12-10 | [PR #100](https://github.com/thedatumorg/TSB-AD/pull/100) | Docs for CSV provenance (comment still has placeholder `<PR_URL>`) |
| 2026-12-12 | replay v02 EXIT:0 14:46 | 173-file `f2bf6b3` IForest MAE 1.39×10⁻¹⁶; skip-window PCA MAE 0.0041 |
| 2026-12-12 | `5cd5aaa` | Record the 173-file `f2bf6b3` replay and TSB-AD#97 table provenance |
| 2026-12-15 | tag `v0.2.0` | 173-file log, source tables, Holm + Hodges–Lehmann; concept DOI unchanged; version DOI later |

## Last two weeks (2026-12-01 to 2026-12-15)

v0.1.1 was tagged **2026-12-07**. The TSB-AD question is
[issue #97](https://github.com/thedatumorg/TSB-AD/issues/97). On **2026-12-10**
[zibranxo confirmed](https://github.com/thedatumorg/TSB-AD/issues/97#issuecomment-7598610226)
that `multi_mergedTable_VUS-PR.csv` is the `f2bf6b3` detectors and was not
regenerated; screenshot `docs/screenshots/tsb_ad_issue97_comment.png`. Docs
PR: [#100](https://github.com/thedatumorg/TSB-AD/pull/100) (the live comment
still says `<PR_URL>`). On **2026-12-09** 173 of 180 Eval files were scored
(PyPI TSB-AD==1.5 IForest/LOF/PCA; compact MTAD-GAT). On **2026-12-12** the
`f2bf6b3` replay finished (EXIT:0 14:46) and was recorded in
[`5cd5aaa`](https://github.com/ormollef/telco-kpi-anomaly-benchmark/commit/5cd5aaa051923476a37db40fdba64786b910cebe).
On `057_SMD` under PyPI TSB-AD==1.5, IForest and LOF match the maintainers;
PCA VUS-PR is 0.5141 vs their 0.3923 (cause not asserted). Tag **v0.2.0**
is this release. Zenodo will mint a new version DOI in the same concept
record; that DOI is a later commit, not this one.

Repo URL: https://github.com/ormollef/telco-kpi-anomaly-benchmark  
Publication date (v0.1.1): 2026-12-07  
v0.2.0 date: 2026-12-15  
v0.1.1 version DOI: [10.5281/zenodo.24918581](https://doi.org/10.5281/zenodo.24918581)  
Concept DOI: [10.5281/zenodo.24918580](https://doi.org/10.5281/zenodo.24918580)  
Joint report (2026-12-16): [10.5281/zenodo.25277664](https://doi.org/10.5281/zenodo.25277664) (concept [10.5281/zenodo.25277663](https://doi.org/10.5281/zenodo.25277663)); record https://zenodo.org/records/25277664; screenshot `docs/screenshots/zenodo_25277664.png`  
GitHub Release v0.1.1: https://github.com/ormollef/telco-kpi-anomaly-benchmark/releases/tag/v0.1.1  
GitHub Release v0.2.0: https://github.com/ormollef/telco-kpi-anomaly-benchmark/releases/tag/v0.2.0  
Zenodo (v0.1.1 record): https://zenodo.org/records/24918581  
TSB-AD issue: https://github.com/thedatumorg/TSB-AD/issues/97  
TSB-AD maintainer comment: https://github.com/thedatumorg/TSB-AD/issues/97#issuecomment-7598610226  
TSB-AD docs PR: https://github.com/thedatumorg/TSB-AD/pull/100

## Protocol

| Item | Number |
|------|--------|
| Scored (v0.1.1) | **26 of 180** TSB-AD-M Eval (14 MSL, 8 SMAP, 4 TAO) |
| Not scored in v0.1.1 | remaining **154** Eval series |
| v0.2.0 list | **173 of 180** (`configs/tsb_ad_m_eval_v02.txt`); eval commit `a0ac185`; recorded `5cd5aaa`; tag `v0.2.0` |
| Excluded as too large (≥50 MB in the zip) | CreditCard `137` (1/1); PSM `115` (1/1); SWaT `172` (1/2); CATSv2 4/5 (`139`,`141`,`142`,`143`). List: `configs/tsb_ad_m_eval_v02_excluded.txt` |
| TELCO | not downloaded (DataPort login + paid subscription); no telco KPI series scored |
| Compact MTAD-GAT on 173 files | **done** 2026-12-09 (173×3, 20 epochs; `results/neural_eval_v02.csv`) |
| v0.2 IForest/LOF/PCA | **173/173** 2026-12-09 01:06; LOF vs CSV MAE **0.0052**, Spearman **0.989**; IForest MAE 0.126; PCA MAE 0.159 |
| v0.2 our-run means (seed-mean IForest) | IForest 0.257, LOF 0.141, PCA 0.431, MTAD-GAT 0.350 (median 0.175). Per-source table, not the overall mean, is the summary. |
| v0.2 pre-`684d383` replay on 173 | **done** 2026-12-12 14:46; IForest MAE **1.39×10⁻¹⁶** (173/173 ae<1e-12); skip-window PCA MAE **0.0041**, Spearman 0.997 |
| LOF vs GitHub CSV | MAE **0.013**, Spearman **0.986** |
| IForest PyPI TSB-AD==1.5 vs CSV, seed 0 | MAE 0.278565 (26 files); 0.126 (173 files) |
| PCA PyPI TSB-AD==1.5 vs CSV | MAE 0.184726 → skip-window **0.0049** (26); 0.159 / skip-window 0.0041 (173) |
| `057_SMD` PCA under PyPI TSB-AD==1.5 | ours 0.5141 vs maintainers 0.3923; IForest and LOF matched; cause not asserted |
| IForest ≤2024 replay (sklearn 1.9.1, numpy 1.26.4) | MAE **1.35×10⁻¹⁶** on 26 scored files |
| sklearn 1.3.2 vs 1.9.1 (PyPI TSB-AD==1.5 path) | IForest VUS-PR identical to 1e-16 |

## Compact MTAD-GAT (not a ranking)

78 runs (26×3, 20 epochs). Mean 0.404, median 0.214.  
Wilcoxon vs IForest (PyPI TSB-AD==1.5): p=0.58 (Holm **0.71**); vs PCA: p=0.35 (Holm **0.71**); vs LOF: p=6.2×10⁻⁶ (Holm **1.9×10⁻⁵**).
