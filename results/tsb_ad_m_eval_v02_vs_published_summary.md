# TSB-AD-M vs published VUS-PR

| detector | n_series | mean_ours | mean_published | mae | rmse | spearman | pipeline_ok | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IForest | 173 | 0.2589 | 0.2054 | 0.1261 | 0.2206 | 0.7557 | False | Protocol matches on LOF. TSB-AD 1.5 IForest/PCA disagree with the GitHub CSV. Pre-684d383 replay (no multivariate window; IForest zscore axis=1) is consistent with both on 26/180 files. See docs/report.md §4.4. |
| LOF | 173 | 0.1412 | 0.1418 | 0.0052 | 0.0301 | 0.9887 | True | Close to published TSB-AD-M VUS-PR on this subset. |
| PCA | 173 | 0.4307 | 0.3136 | 0.1592 | 0.2539 | 0.8430 | False | Protocol matches on LOF. TSB-AD 1.5 IForest/PCA disagree with the GitHub CSV. Pre-684d383 replay (no multivariate window; IForest zscore axis=1) is consistent with both on 26/180 files. See docs/report.md §4.4. |
