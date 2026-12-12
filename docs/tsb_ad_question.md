# Question for TSB-AD (not a bug report)

Opened as [thedatumorg/TSB-AD#97](https://github.com/thedatumorg/TSB-AD/issues/97)
(issue; Discussions are off). Tone: question, not “you have a bug”.
Repository: https://github.com/ormollef/telco-kpi-anomaly-benchmark
Software DOI: https://doi.org/10.5281/zenodo.24918581

---

**Title:** How were the multivariate IForest and PCA columns in `multi_mergedTable_VUS-PR.csv` produced?

We ran the official TSB-AD-M protocol on **26 of 180** Eval files (MSL / SMAP / TAO). We are not claiming an error in the benchmark. Reproduction: https://github.com/ormollef/telco-kpi-anomaly-benchmark (`v0.1.1`, DOI 10.5281/zenodo.24918581).

**What matched under TSB-AD 1.5.** LOF matches the current GitHub CSV on these 26 files (MAE 0.013, Spearman 0.986): `Optimal_Multi` as in package 1.5, full-series scores, `get_metrics` with `find_length_rank` on channel 0.

**What did not match under TSB-AD 1.5.**

| Detector | Mean VUS-PR (TSB-AD 1.5) | GitHub CSV (same 26 files) | MAE |
|----------|--------------------------|----------------------------|-----|
| LOF | 0.204 | 0.200 | 0.013 |
| IForest (seed 0) | 0.450 | 0.280 | 0.279 |
| PCA | 0.340 | 0.259 | 0.185 |

**What we found.** `git diff` between `f2bf6b3` (2024-11-06) and `684d383` (2025-01-17) shows that before `684d383`, `run_IForest` passed `sub=False` (no `Window.convert` on multivariate input) and IForest applied `zscore(X, axis=1, ddof=1)`. Replaying that older IForest on these 26 files is **consistent with** the GitHub IForest column (MAE 1.35×10⁻¹⁶). Skip-window PCA is consistent with the PCA column (MAE 0.0049). Replay: `scripts/replay_2024_windowing.py --iforest-zscore` (Python 3.11, scikit-learn **1.9.1**, numpy **1.26.4**, scipy 1.17.1, TSB-AD 1.5). Other equivalent code paths are not ruled out. We did not replay the remaining 154 Eval series.

**Question.** Were the multivariate IForest and PCA columns in `multi_mergedTable_VUS-PR.csv` produced with the pre-`684d383` detectors (`sub=False`, IForest `zscore` on axis 1) and `Optimal_Multi` as of `f2bf6b3`? If a TSB-AD 1.5 user should treat those two columns as tied to that source, that would be useful to document.

<details>
<summary>What we ruled out or could not check</summary>

1. **sklearn version.** sklearn 1.3.2 vs 1.9.1 leaves the IForest VUS-PR table identical to within floating-point tolerance on the 1.5 path.
2. **Hyperparameters.** Constructed instances: IForest `n_estimators=25`, `max_features=0.8`, `random_state=0`; PCA `n_components=0.25`. These equal `Optimal_Multi` in TSB-AD 1.5. We do not treat the LOF match as proof of the IForest/PCA HPs.
3. **Three IForest seeds.** Seeds `{0, 42, 123}` on the 1.5 path still give MAE 0.268.
4. **pyod.** Runtime imports are sklearn IsolationForest and sklearn PCA.
5. **Series files.** We have no author checksums. The replay matches the current GitHub CSV to 1e-16 on all 26 scored files, which is consistent with our copies matching those used to produce it. We cannot say more about the 2024 data dump or the table in the paper. Our reference is the current repo CSV, not the paper PDF. The remaining 154 Eval series were not replayed.
6. **008_MSL without zscore.** 12 seeds, std 0.13, range 0.20–0.56; did not reach the published 0.875 in those 12 seeds. With zscore axis=1, seed 0 matches.

</details>

---

## Reply (2026-12-10) and 173-file replay

[zibranxo](https://github.com/thedatumorg/TSB-AD/issues/97) confirmed the
CSV is the `f2bf6b3` detectors (`35ba9c3` / `82484f0`). Documentation:
[PR #100](https://github.com/thedatumorg/TSB-AD/pull/100). `684d383`+`6342f12`
(package 1.5) and `9179dee` (PR #79, `main`) changed the code without
regenerating the table. Follow-up text to paste: `docs/tsb_ad_issue97_followup.md`.

Replay on 173 Eval files (finished 2026-12-12):

| Detector | n | MAE vs CSV | Spearman |
|----------|---|------------|----------|
| IForest (no window, zscore axis=1) | 173 | **1.39×10⁻¹⁶** | 1.000 |
| PCA (skip-window, 1.5 detector) | 173 | 0.0041 | 0.997 |

On `057_SMD` the f2bf6b3-path numbers match the maintainer check to 16
decimals. PCA leftover vs CSV is `StandardScaler` vs 1.5 `zscore`, not a
second windowing gap.
