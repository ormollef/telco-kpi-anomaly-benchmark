# Results

CSV files in this folder are the deliverable tables.

| File | What it is |
|------|------------|
| `reference/tsb_ad_m_published_vus_pr.csv` | Published TSB-AD-M VUS-PR for IForest / LOF / PCA (copied from the public TSB-AD result table) |
| `tsb_ad_m_eval.csv` | Our official-protocol runs (26 Eval series, IForest seeds 0/42/123) |
| `tsb_ad_m_eval_mean_std.csv` | Mean ± std over seeds |
| `tsb_ad_m_vs_published.csv` | Per-file ours vs published (IForest at seed 0) |
| `tsb_ad_m_vs_published_summary.csv` | MAE / Spearman vs the published table |
| `neural.csv` | Compact MTAD-GAT reimplementation, several seeds. **Not a ranking vs baselines.** |
| `paper_reported_telco.csv` | Numbers copied from Malacarne et al., Tables VI and VIII |
| `comparison_with_paper.csv` | Those cells plus an explicit “not reproduced” note |
| `telco_status.json` | DataPort / dblp access status |

`paper_reported_telco.csv` and the published TSB-AD reference are committed.
The rest appear after `./reproduce.sh`.

v0.2 log (not a tagged release): `tsb_ad_m_eval_v02.csv` and
`neural_eval_v02.csv` are 173 of 180 Eval files. LOF vs GitHub CSV MAE
**0.0052** / Spearman **0.989**. Coverage by source:
`eval_v02_coverage_by_source.md`. Per-source VUS-PR:
`our_runs_v02_by_source.md`. Wilcoxon + Hodges–Lehmann:
`our_runs_v02_wilcoxon.csv`. Friedman–Nemenyi: `our_runs_v02_friedman.md`.
Summary: `our_runs_v02_summary.md`. Pre-`684d383` replay on 173 files:
`sklearn_snapshot/iforest_f2bf6b3_nowindow_zscore_v02.csv` (MAE 1.39e-16),
`sklearn_snapshot/pca_be4f095_windowing_v02.csv` (MAE 0.0041),
`replay_2024_v02_vs_published.md`. TSB-AD#97 / PR #100 confirmed the CSV.

v0.1.1: LOF MAE 0.013 / Spearman 0.986 on 26 of 180 Eval files. sklearn
1.3.2 is ruled out for the TSB-AD 1.5 IForest gap. Pre-`684d383` IForest
(no window, zscore axis=1; sklearn 1.9.1, numpy 1.26.4) is consistent with
the GitHub CSV (MAE 1.35e-16). Skip-window PCA MAE 0.005. `our_runs_per_series.csv`
has `IForest_le2024` for CSV check only; Wilcoxon uses TSB-AD 1.5 IForest
with Holm on the three MTAD-GAT pairs.
