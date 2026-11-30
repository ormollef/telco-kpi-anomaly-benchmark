# TSB-AD-M vs published VUS-PR

| detector | n_series | mean_ours | mean_published | mae | rmse | spearman | pipeline_ok | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IForest | 26 | 0.4501 | 0.2800 | 0.2786 | 0.3660 | 0.3935 | False | Protocol matches on LOF. TSB-AD 1.5 IForest/PCA disagree with the GitHub CSV. Pre-684d383 replay (no multivariate window; IForest zscore axis=1) is consistent with both on 26/180 files. See docs/report.md §4.4. |
| LOF | 26 | 0.2038 | 0.1999 | 0.0135 | 0.0282 | 0.9856 | True | Close to published TSB-AD-M VUS-PR on this subset. |
| PCA | 26 | 0.3405 | 0.2586 | 0.1847 | 0.2581 | 0.6472 | False | Protocol matches on LOF. TSB-AD 1.5 IForest/PCA disagree with the GitHub CSV. Pre-684d383 replay (no multivariate window; IForest zscore axis=1) is consistent with both on 26/180 files. See docs/report.md §4.4. |
