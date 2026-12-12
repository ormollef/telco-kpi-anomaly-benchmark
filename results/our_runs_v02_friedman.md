# Friedman and Nemenyi CD (our runs, not a ranking)

Rank 1 is highest VUS-PR. Nemenyi CD at α=0.05. Series-level n=173 overstates significance because families share structure. Source-level uses the mean of each family (15 sources scored).

| level | n | k | alpha | friedman_chi2 | friedman_p | q_alpha | cd | avg_rank_IForest | avg_rank_LOF | avg_rank_PCA | avg_rank_MTAD-GAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| series (independence overstated) | 173 | 4 | 0.0500 | 128.7988 | 0.0000 | 2.5690 | 0.3566 | 2.5549 | 3.3873 | 1.9711 | 2.0867 |
| source means (n=15 families) | 15 | 4 | 0.0500 | 11.7200 | 0.0084 | 2.5690 | 1.2111 | 2.3333 | 3.4667 | 2.0000 | 2.2000 |

## Pairwise |R_i − R_j| vs CD

| level | a | b | avg_rank_a | avg_rank_b | rank_diff | cd | nemenyi_sig_0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| series | IForest | LOF | 2.5549 | 3.3873 | 0.8324 | 0.3566 | True |
| series | IForest | PCA | 2.5549 | 1.9711 | 0.5838 | 0.3566 | True |
| series | IForest | MTAD-GAT | 2.5549 | 2.0867 | 0.4682 | 0.3566 | True |
| series | LOF | PCA | 3.3873 | 1.9711 | 1.4162 | 0.3566 | True |
| series | LOF | MTAD-GAT | 3.3873 | 2.0867 | 1.3006 | 0.3566 | True |
| series | PCA | MTAD-GAT | 1.9711 | 2.0867 | 0.1156 | 0.3566 | False |
| source | IForest | LOF | 2.3333 | 3.4667 | 1.1333 | 1.2111 | False |
| source | IForest | PCA | 2.3333 | 2.0000 | 0.3333 | 1.2111 | False |
| source | IForest | MTAD-GAT | 2.3333 | 2.2000 | 0.1333 | 1.2111 | False |
| source | LOF | PCA | 3.4667 | 2.0000 | 1.4667 | 1.2111 | True |
| source | LOF | MTAD-GAT | 3.4667 | 2.2000 | 1.2667 | 1.2111 | True |
| source | PCA | MTAD-GAT | 2.0000 | 2.2000 | 0.2000 | 1.2111 | False |
