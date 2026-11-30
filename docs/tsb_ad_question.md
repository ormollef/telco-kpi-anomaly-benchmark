# Question for TSB-AD (not a bug report)

Status: draft. This checkout has no `gh` login and no GitHub remote. Paste
into a GitHub issue or discussion on
[thedatumorg/TSB-AD](https://github.com/thedatumorg/TSB-AD) if you file it.
Tone: question, not “you have a bug”.

---

**Title:** How was `multi_mergedTable_VUS-PR.csv` produced for multivariate IForest / PCA?

We are reproducing the official TSB-AD-M protocol on 26 Eval files (MSL / SMAP / TAO) with package **TSB-AD 1.5**. We are **not** claiming an error in the benchmark; we would like to know which detector source the published multivariate IForest and PCA columns came from.

**What matches**

- LOF recovers the published column on these 26 files: MAE 0.013, Spearman 0.986. On the four TAO series the LOF match is exact. We use `Optimal_Multi_algo_HP_dict`, full-series scores, and `get_metrics` with `slidingWindow = find_length_rank(data[:,0], rank=1)` as in `benchmark_exp/Run_Detector_M.py`.
- Our copy of the published numbers is identical to the current GitHub file `benchmark_exp/benchmark_eval_results/multi_mergedTable_VUS-PR.csv` (max absolute difference 0 on these 26 files).

**What does not match under TSB-AD 1.5**

| Detector | Mean VUS-PR (ours, TSB-AD 1.5) | Published (same 26 files) | MAE | Spearman |
|----------|--------------------------------|---------------------------|-----|----------|
| LOF | 0.204 | 0.200 | 0.013 | 0.986 |
| IForest (seed 0) | 0.450 | 0.280 | 0.279 | 0.394 |
| PCA | 0.340 | 0.259 | 0.185 | 0.647 |

**What we excluded**

1. **sklearn version.** TSB-AD commit `be4f095` (2024-07-19) pins `scikit_learn==1.3.2`. Re-running IForest and PCA on sklearn 1.3.2 vs 1.9.1 leaves IForest MAE identical to working precision (difference < 1e-16). PCA MAE moves by < 0.0002. sklearn version is excluded.
2. **Hyperparameters.** If we had used wrapper defaults (`LOF n_neighbors=30`, `metric=minkowski`), LOF would not match. We pass `Optimal_Multi` (`n_estimators=25`, `max_features=0.8`; `n_neighbors=50`, `metric=euclidean`; `n_components=0.25`).
3. **pyod.** Runtime imports are `sklearn.ensemble.IsolationForest` and `sklearn.decomposition.PCA`.
4. **Averaging IForest seeds.** Seeds `{0, 42, 123}` give MAE 0.279 / 0.261 / 0.266 vs the published column. The mean of those three runs is still MAE 0.268.
5. **Wrong table file.** See identity with the GitHub CSV above.

**What we could not exclude**

TSB-AD 1.5 always calls `Window(window=slidingWindow).convert(X)` inside IForest and PCA, including when `n_features > 1` (commit `684d383`, 2025-01-17, “add window function for multivariate”). Commit `be4f095` (2024-07-19) windowed only when `n_features == 1`.

Replaying that 2024 rule (identity `Window.convert` on multivariate input, same HPs and metric window) on the same 26 files:

| Detector | MAE vs published | Spearman |
|----------|------------------|----------|
| PCA | **0.0049** | **0.990** |
| IForest (seed 0) | 0.073 | 0.917 |

PCA is recovered for practical purposes. IForest is much closer than 0.279 but not closed (largest residual: `008_MSL`, abs 0.394). We hashed our 26 Eval files; we did not find author checksums, so a dataset-version difference is still possible.

**Question**

Did the published multivariate IForest and PCA columns in `multi_mergedTable_VUS-PR.csv` come from the 2024 detectors that skip `Window.convert` when `n_features > 1`? If a later TSB-AD 1.5 user should treat those two columns as tied to the pre-`684d383` source, that would be useful to document. Happy to share commands, environment pins, and per-file tables.
