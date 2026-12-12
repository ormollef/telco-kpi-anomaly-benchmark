# Our runs 173 files — Wilcoxon (Holm on MTAD-GAT pairs only; not a ranking)

Family 2 of the six pairwise tests. Median and Hodges–Lehmann sit next to p. n=173 series from 15 sources; Wilcoxon treats them as independent.

| a | b | n | median_a-b | hodges_lehmann_a-b | mean_a-b | wilcoxon_stat | p | a_wins | b_wins | ties | holm_family | p_holm | reject_holm_0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IForest | LOF | 173 | 0.0429 | 0.0686 | 0.1161 | 2844.0000 | 0.0000 | 126 | 47 | 0 |  |  | False |
| IForest | PCA | 173 | -0.1007 | -0.1488 | -0.1733 | 3067.0000 | 0.0000 | 55 | 118 | 0 |  |  | False |
| IForest | MTAD-GAT | 173 | -0.0057 | -0.0378 | -0.0928 | 5524.0000 | 0.0024 | 69 | 104 | 0 | MTAD-GAT vs {IForest,LOF,PCA} | 0.0024 | True |
| LOF | PCA | 173 | -0.1838 | -0.2660 | -0.2894 | 803.0000 | 0.0000 | 31 | 142 | 0 |  |  | False |
| LOF | MTAD-GAT | 173 | -0.0699 | -0.1504 | -0.2089 | 1261.0000 | 0.0000 | 28 | 145 | 0 | MTAD-GAT vs {IForest,LOF,PCA} | 0.0000 | True |
| PCA | MTAD-GAT | 173 | 0.0025 | 0.0618 | 0.0805 | 5370.0000 | 0.0011 | 91 | 82 | 0 | MTAD-GAT vs {IForest,LOF,PCA} | 0.0022 | True |
