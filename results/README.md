# Results

CSV files in this folder are the deliverable tables.

| File | Stage |
|------|--------|
| `paper_reported_telco.csv` | Numbers copied from Malacarne et al., Tables VI and VIII |
| `week1_iforest_tsb.csv` | IForest + VUS-PR on TSB-AD-U (written by `reproduce.sh`) |
| `baselines.csv` | IForest / LOF / PCA |
| `neural.csv` | Compact MTAD-GAT reimplementation |
| `comparison_with_paper.csv` | Paper vs this repo, with an explicit match/mismatch note |

`paper_reported_telco.csv` is committed. The other CSVs appear after you run
`./reproduce.sh`.
