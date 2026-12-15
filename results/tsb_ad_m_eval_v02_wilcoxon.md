# PyPI TSB-AD==1.5 IForest/LOF/PCA on 173 Eval files — Wilcoxon + Holm

Six pairwise Wilcoxon tests were run in two Holm families of three. This table is family 1. Effect size is median(a−b) and Hodges–Lehmann; p-values are not a method ranking. Series are not independent.

| a | b | n | median_a-b | hodges_lehmann_a-b | mean_a-b | wilcoxon_stat | p | a_wins | b_wins | ties | holm_family | p_holm | reject_holm_0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IForest | LOF | 173 | 0.0429 | 0.0686 | 0.1161 | 2844.0000 | 0.0000 | 126 | 47 | 0 | {IForest,LOF,PCA} | 0.0000 | True |
| IForest | PCA | 173 | -0.1007 | -0.1488 | -0.1733 | 3067.0000 | 0.0000 | 55 | 118 | 0 | {IForest,LOF,PCA} | 0.0000 | True |
| LOF | PCA | 173 | -0.1838 | -0.2660 | -0.2894 | 803.0000 | 0.0000 | 31 | 142 | 0 | {IForest,LOF,PCA} | 0.0000 | True |
