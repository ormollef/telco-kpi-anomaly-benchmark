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

v0.1 sanity check: LOF MAE 0.013 / Spearman 0.986 (protocol pass). sklearn
1.3.2 is excluded for the IForest/PCA gap. 2024-style multivariate
`Window.convert` recovers PCA (MAE 0.005) and cuts IForest MAE to 0.073.
See `sklearn_snapshot/exclusion_checklist.csv` and `docs/report.md` §4.4.
Compact MTAD-GAT: `neural_eval.csv` (78 runs). Our-run comparison:
`our_runs_per_series.csv`, `our_runs_wilcoxon.csv` — not the published
TSB-AD table.
