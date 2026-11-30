# Achievement journal

Dates, commits, and numbers to reuse in letters. Do not reconstruct these
from memory a year later.

Repository: `telco-kpi-anomaly-benchmark`. No GitHub remote on the machine
that produced v0.1.0. Tag: `v0.1.0` (2026-11-30). First commit:
`a68a30a` (2026-11-30) — initial honest pipeline.

## Protocol (the v0.1 claim)

| Item | Number | Where |
|------|--------|-------|
| Eval subset | 26 files (14 MSL, 8 SMAP, 4 TAO) | `configs/tsb_ad_m_eval_subset.txt` |
| LOF vs published VUS-PR | MAE **0.013**, Spearman **0.986**, mean 0.204 vs 0.200 | `docs/report.md` §4.1 |
| TAO LOF after `find_length_rank` | exact match (MAE ~0) | §4.2 |
| IForest vs published, TSB-AD 1.5, sklearn 1.9.1, seed 0 | MAE 0.278565, Spearman 0.394 | `results/tsb_ad_m_vs_published_summary.csv` |
| PCA vs published, same stack | MAE 0.184726, Spearman 0.647 | same |
| IForest sklearn 1.3.2 vs 1.9.1 | MAE identical to 1e-16 | `results/sklearn_snapshot/` |
| “Byte for byte” | identity of the **VUS-PR table**, not IsolationForest score vectors | §4.3 |

## Remaining IForest/PCA candidates (2026-11-30)

Recorded as excluded / not excluded in
`results/sklearn_snapshot/exclusion_checklist.csv` and `docs/report.md` §4.4.

| Check | Verdict |
|-------|---------|
| sklearn 1.3.2 vs 1.9.1 | excluded |
| wrapper defaults instead of Optimal_Multi | excluded |
| pyod at runtime | excluded |
| published value = mean of several IForest seeds | excluded (3-seed mean MAE still 0.268) |
| wrong GitHub CSV | excluded (max abs 0 vs current `multi_mergedTable_VUS-PR.csv`) |
| dataset checksums vs authors | not excluded (no author hashes) |
| TSB-AD 1.5 multivariate `Window.convert` (commit `684d383`, 2025-01-17) vs 2024 `n_features==1` only | **not excluded — leading candidate** |
| PCA under 2024 windowing replay | MAE **0.0049**, Spearman **0.990** | `pca_be4f095_windowing.csv` |
| IForest under 2024 windowing replay | MAE **0.073**, Spearman **0.917** | `iforest_be4f095_windowing.csv` |

Question for TSB-AD authors: `docs/tsb_ad_question.md`. Not filed from this
checkout (`gh` not logged in).

## Compact MTAD-GAT log (not a ranking)

| Item | Number |
|------|--------|
| Tuning | 6 files, grid window {32,64} × GRU 64, 10 epochs, seed 0 |
| Frozen HPs | window **64**, GRU **64** (Tuning median 0.203 vs 0.192) |
| Eval | **78** runs = 26 files × seeds {0, 42, 123}, 20 epochs |
| Overall VUS-PR | mean 0.404, **median 0.214**, Q25 0.086, Q75 0.688 |
| By source (run-level) | MSL mean 0.357 median 0.213; SMAP 0.189 / 0.129; TAO 0.999 / 1.000 |

## Our-run comparison (same 26 files, our protocol)

Label these “our runs”, not the TSB-AD published table.

| Pair | Wilcoxon p (two-sided) | wins |
|------|------------------------|------|
| MTAD-GAT vs IForest | 0.582 | 12 / 14 (0 ties) |
| MTAD-GAT vs LOF | 6.17e-6 | 24 / 2 |
| MTAD-GAT vs PCA | 0.353 | 17 / 9 |
| Per-series winner | MTAD-GAT 11, IForest 9, PCA 6, LOF 0 | `results/our_runs_per_series.csv` |
| TAO | all 4 series: MTAD-GAT | |

Do not write “MTAD-GAT is better/worse”. Write “in our setup”: 26 files, one
HP set, 20 epochs, Tuning slice of six files.

## Access

- TELCO: IEEE DataPort login + paid subscription ($40/month as of 2026-11).
  Not downloaded. Future work. DOI 10.21227/skpg-0539.
- COOPER: retrieved via `huggingface_hub.snapshot_download`; no official AD
  labels. Not used for v0.1 evaluation.

## Environment at v0.1.0

Python 3.11, `requirements.lock.txt`. Notable pins: `TSB_AD==1.5`,
`scikit-learn==1.9.1`, `numpy==1.26.4`, `scipy==1.17.1`, `torch==2.15.0`.
sklearn 1.3.2 snapshot: `.venv-sklearn132`, numpy 1.26.4, scipy 1.13.1.
