# Do general TSAD benchmarks transfer to telecom KPIs?

Aleksei Zhizhkov  
Independent researcher · ORCID [0009-0009-3018-2486](https://orcid.org/0009-0009-3018-2486)  
16 December 2026 · technical report (not a new method) · doi:[10.5281/zenodo.25277664](https://doi.org/10.5281/zenodo.25277664)

TSB-AD-M ranks detectors on a mixed public collection. This note reruns that protocol on 173 of 180 Eval series and then, unchanged in the scoring function, on EON1-Cell-U: ten labelled synthetic cell KPIs. LOF matches the GitHub VUS-PR table. Isolation Forest and PCA do not under PyPI TSB-AD==1.5; the maintainers confirmed those columns were produced by earlier detector code ([TSB-AD#97](https://github.com/thedatumorg/TSB-AD/issues/97)). On EON, Isolation Forest (seed 0), a compact MTAD-GAT, and a Z-Score ATH baseline differ by 0.014 in mean VUS-PR, inside Isolation Forest's seed spread. Setting the metric window to two days moves Isolation Forest by 0.12. A pooled TSB-AD-M ranking is not recovered as a ranking on these ten series.

## 1. Introduction and question

Public time-series anomaly detection (TSAD) tables mix spacecraft telemetry, ECG, industrial traces, and a few other sources. A reader who monitors radio-access KPIs has no direct test of whether those gaps survive on labelled cell counters. Live operator dumps such as TELCO sit behind a paid DataPort login and are not scored here. The check that is possible is this: run one documented protocol on TSB-AD-M and on Ericsson's EON1-Cell-U, and record which patterns repeat.

## 2. Data and protocol

Two corpora, one scoring function. Detector tables below are **our runs** under PyPI TSB-AD==1.5 unless a column is marked GitHub CSV.

**TSB-AD-M.** Multivariate Eval list of Liu and Paparrizos (NeurIPS 2024): 180 files. This log scores 173. Seven files of at least 50 MB were skipped, so the slice is not a uniform subsample: CreditCard and PSM are missing entirely, CATSv2 keeps 1 of 5, SWaT keeps 1 of 2 (Table 1). Series that share a source family are not independent. Raw CSVs come from `TSB-AD-M.zip` (thedatum.org) and are not committed. TSB-AD is Apache-2.0.

**EON1-Cell-U.** Ten univariate KPIs (A–J), 15-minute reporting period, 96 points per day. Ericsson Research released the series; Isaac and Sharma (COMSNETS 2024) describe them as synthetic cell KPI that domain experts judged similar to real network KPI. Official splits: train 2023-02-01 to 2023-02-28 (n=2688, no anomalies); validation 2023-03-01 to 2023-03-31 (n=2976, labelled, not used for training because of shared subsequences with test); test 2023-04-01 to 2023-04-30 (n=2880, scored). CSV labels are in {-1, 0, 1}; any nonzero label is mapped to 1 in memory for VUS-PR. Binarized label files are not published. The Ericsson README badge is CC BY-ND 4.0; the `LICENSE` file is CC BY-NC-ND 4.0. This work follows the stricter reading and does not redistribute the CSV. Clarification was requested in [EricssonResearch/eon#1](https://github.com/EricssonResearch/eon/issues/1).

**Scoring.** VUS-PR from `TSB_AD.evaluation.metrics.get_metrics` (Paparrizos et al., PVLDB 2022). The metric buffer is the per-series ACF window `find_length_rank` on channel 0, not a global 100. Scores are min-max scaled to [0, 1]. Isolation Forest uses `n_jobs=1` and seeds {0, 42, 123}; seed 0 is the TSB-AD class default and is the seed compared with the GitHub table. LOF and PCA are treated as one run.

Hyperparameters are the package dictionaries, chosen on TSB-AD, not on EON. TSB-AD-M is multivariate, so **Optimal_Multi** applies (Isolation Forest `n_estimators=25`, `max_features=0.8`; PCA `n_components=0.25`). Classical detectors run on the full series. EON is univariate, so **Optimal_Uni** applies (Isolation Forest `n_estimators=200`). Classical detectors on EON are transductive on the test month. Compact MTAD-GAT (Zhao et al., ICDM 2020 architecture, our code) uses window 64, GRU 64, 20 epochs; those sizes were frozen on a TSB-AD Tuning slice before Eval and reused on EON, trained on the EON train month only. Feature attention is a no-op on a 1-D series. ATH on EON is a Z-Score fit on train plus Algorithm 1 of Isaac and Sharma (`periodicity_limit=3`, `proportion_limit=0.01`). It is not the QBSD+Z-Score path in that paper's Table I. Ericsson's ATH patent (WO2021176460A1) is noted; the baseline is a research comparison.

Paired Wilcoxon signed-rank tests use Holm correction on the family of three compact-MTAD-GAT comparisons. Effect size is the paired median and the Hodges-Lehmann estimator of a-b. Friedman–Nemenyi is reported at series level (n=173) and at source level (15 family means). Series-level tests treat dependent files as independent and overstate significance.

**Table 1.** TSB-AD-M Eval coverage. Seven exclusions are files ≥50 MB.

| source | total | scored | excluded |
| --- | ---: | ---: | ---: |
| SVDB | 28 | 28 | 0 |
| Exathlon | 25 | 25 | 0 |
| SMAP | 25 | 25 | 0 |
| GHL | 23 | 23 | 0 |
| SMD | 20 | 20 | 0 |
| MSL | 14 | 14 | 0 |
| MITDB | 11 | 11 | 0 |
| TAO | 11 | 11 | 0 |
| OPPORTUNITY | 7 | 7 | 0 |
| CATSv2 | 5 | 1 | 4 |
| LTDB | 4 | 4 | 0 |
| SWaT | 2 | 1 | 1 |
| CreditCard | 1 | 0 | 1 |
| PSM | 1 | 0 | 1 |
| Daphnet, GECCO, Genesis | 1 each | 1 each | 0 |
| all | 180 | 173 | 7 |

## 3. Protocol check

On the 173 scored files, PyPI TSB-AD==1.5 LOF matches the current GitHub CSV `multi_mergedTable_VUS-PR.csv` (Table 2). That match includes the metric buffer: an earlier global `slidingWindow=100` broke agreement on TAO (point anomalies with a 100-step buffer). Switching to `find_length_rank` per series restored the LOF column.

Isolation Forest and PCA on the same wrappers do not match that CSV. Pinning scikit-learn 1.3.2 versus 1.9.1 on the 26-file laptop slice left the Isolation Forest VUS-PR table identical to floating-point tolerance; sklearn version is ruled out for the 1.5-path gap.

A replay of the pre-`684d383` detectors (no `Window.convert` on multivariate input; Isolation Forest `zscore` on axis 1) matches the GitHub Isolation Forest column on all 173 files (MAE 1.39e-16, Spearman 1). Skip-window PCA, still using the 1.5 detector that adds `zscore`, has MAE 0.0041 (Spearman 0.997; 104 of 173 rows agree to 1e-12). The leftover is `StandardScaler` in the CSV path versus the later `zscore`, not a second windowing effect.

[zibranxo](https://github.com/thedatumorg/TSB-AD/issues/97#issuecomment-7598610226) confirmed that reconstruction on 10 December 2026. The CSV was uploaded in `35ba9c3` (re-serialized in `82484f0`); those baseline columns were not regenerated. At upload, Isolation Forest, PCA, and LOF matched `f2bf6b3`: `sub=False` skipped `Window.convert` on multivariate input; Isolation Forest and LOF used `zscore(..., axis=1, ddof=1)`; PCA used `StandardScaler` without `zscore`; Optimal_Multi hyperparameters are the same as today. Two later changes moved the code without updating the CSV: `684d383` and `6342f12` (package 1.5) dropped `sub=False` and defaulted `run_IForest` / `run_PCA` to `slidingWindow=100`; `9179dee` ([PR #79](https://github.com/thedatumorg/TSB-AD/pull/79)) switched multivariate z-score to axis 0, so LOF on `main` also diverges. The LOF match here is for **PyPI TSB-AD==1.5**, not `main`. [PR #100](https://github.com/thedatumorg/TSB-AD/pull/100) records the provenance. This is a statement about how the CSV was produced, not a claim that published TSB-AD scores are invalid.

On `057_SMD`, Isolation Forest and LOF under PyPI TSB-AD==1.5 match the maintainers' figures to 16 decimals. Our PCA on that file is 0.5141 against their quoted 1.5 value 0.3923. The cause is not asserted.

**Table 2.** Our PyPI TSB-AD==1.5 runs versus the GitHub CSV, 173 files. Isolation Forest at seed 0.

| detector | mean (ours) | mean (CSV) | MAE | Spearman |
| --- | ---: | ---: | ---: | ---: |
| LOF | 0.141 | 0.142 | 0.0052 | 0.989 |
| Isolation Forest | 0.259 | 0.205 | 0.126 | 0.756 |
| PCA | 0.431 | 0.314 | 0.159 | 0.843 |

## 4. Results on TSB-AD-M

Comparisons among detectors use **our runs** under PyPI TSB-AD==1.5, not the GitHub table and not the `f2bf6b3` replay. Isolation Forest and compact MTAD-GAT are per-file means over seeds {0, 42, 123}. The unweighted mean over 173 files is a poor summary: Exathlon (n=25) has PCA mean 0.970 and compact MTAD-GAT 0.910; GHL (n=23) has every method's median at most 0.01; TAO saturates for compact MTAD-GAT (Table 3). Per-series highest score: PCA 80, compact MTAD-GAT 58, Isolation Forest 29, LOF 6.

**Table 3.** Our-run VUS-PR by source (PyPI TSB-AD==1.5). Mean / median.

| source | n | Isolation Forest | LOF | PCA | compact MTAD-GAT |
| --- | ---: | ---: | ---: | ---: | ---: |
| SVDB | 28 | 0.148 / 0.122 | 0.065 / 0.055 | 0.462 / 0.458 | 0.133 / 0.130 |
| Exathlon | 25 | 0.318 / 0.185 | 0.165 / 0.171 | 0.970 / 0.975 | 0.910 / 0.987 |
| SMAP | 25 | 0.333 / 0.339 | 0.079 / 0.043 | 0.295 / 0.215 | 0.186 / 0.093 |
| GHL | 23 | 0.035 / 0.010 | 0.010 / 0.008 | 0.016 / 0.008 | 0.037 / 0.010 |
| SMD | 20 | 0.232 / 0.184 | 0.160 / 0.149 | 0.469 / 0.437 | 0.398 / 0.346 |
| MSL | 14 | 0.454 / 0.417 | 0.147 / 0.100 | 0.309 / 0.264 | 0.357 / 0.208 |
| MITDB | 11 | 0.063 / 0.058 | 0.035 / 0.029 | 0.131 / 0.062 | 0.144 / 0.085 |
| TAO | 11 | 0.681 / 0.649 | 0.791 / 0.824 | 0.819 / 0.869 | 1.000 / 1.000 |
| OPPORTUNITY | 7 | 0.279 / 0.236 | 0.096 / 0.079 | 0.392 / 0.267 | 0.149 / 0.030 |
| LTDB | 4 | 0.394 / 0.379 | 0.191 / 0.197 | 0.500 / 0.465 | 0.267 / 0.292 |
| CATSv2 | 1 | 0.028 | 0.060 | 0.182 | 0.042 |
| Daphnet | 1 | 0.142 | 0.114 | 0.134 | 0.369 |
| GECCO | 1 | 0.034 | 0.130 | 0.097 | 0.030 |
| Genesis | 1 | 0.101 | 0.080 | 0.011 | 0.046 |
| SWaT | 1 | 0.308 | 0.164 | 0.225 | 0.486 |
| all (unweighted) | 173 | 0.257 / 0.184 | 0.141 / 0.086 | 0.431 / 0.340 | 0.350 / 0.175 |

Quartiles of the 173 series: Isolation Forest Q25 0.049, Q75 0.377; LOF 0.028 / 0.171; PCA 0.097 / 0.772; compact MTAD-GAT 0.038 / 0.547 (median of the neural model 0.175).

Paired tests on those 173 rows (Table 4) treat files as independent. Compact MTAD-GAT versus Isolation Forest has Holm p = 2.4e-3 and median difference +0.006. Versus PCA the Holm p is 2.2e-3 and the median is -0.003. Those p-values reflect sample size more than a practical gap. Source-level Friedman on 15 family means: chi-square = 11.72, p = 8.4e-3; Nemenyi critical difference 1.21 separates LOF from PCA and LOF from compact MTAD-GAT only. Compact MTAD-GAT is not separated from Isolation Forest or PCA at the source level. Hyperparameters remain asymmetric: classical methods use the TSB-AD table; the neural model uses one setting from a small Tuning subset and 20 epochs.

**Table 4.** Compact MTAD-GAT versus PyPI TSB-AD==1.5, 173 paired series. Hodges-Lehmann of a-b. Wins count series where a is higher.

| pair | median(a-b) | Hodges-Lehmann | p Holm | wins (a-b) |
| --- | ---: | ---: | ---: | ---: |
| MTAD-GAT vs Isolation Forest | +0.006 | +0.038 | 2.4e-3 | 104-69 |
| MTAD-GAT vs LOF | +0.070 | +0.150 | 6.5e-21 | 145-28 |
| MTAD-GAT vs PCA | -0.003 | -0.062 | 2.2e-3 | 82-91 |

## 5. Results on EON1-Cell-U

Ten series share one generator. They are not independent, and no significance test is reported. Numbers are our runs on the April 2023 test month.

Pooled mean VUS-PR (native metric window): Isolation Forest seed 0 **0.539**; Isolation Forest mean over {0, 42, 123} **0.466**; compact MTAD-GAT seed-mean **0.541**; ATH-ZScore **0.553**; PCA **0.436**; LOF **0.285**. A uniform random scorer, five draws per KPI, same native window, has mean **0.086** (Table 6). Isolation Forest's mean per-KPI seed standard deviation is **0.079** (0.14–0.15 on B, G, H). The 0.014 gap among seed-0 Isolation Forest, compact MTAD-GAT, and ATH sits inside that spread. Using the three-seed Isolation Forest mean instead of seed 0 moves the pooled number by more than the gap between those three methods.

**Table 5.** Test month, n=2880 ROP. Isolation Forest and compact MTAD-GAT: mean ± std over {0, 42, 123}. LOF, PCA, ATH: one run. `wnd` is `find_length_rank` on channel 0.

| KPI | n_anom | rate | wnd | IF seed 0 | IF mean±std | LOF | PCA | ATH | MTAD mean±std |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 33 | 1.15% | 96 | 0.150 | 0.176±0.027 | 0.159 | 0.222 | 0.136 | 0.136±0.000 |
| B | 32 | 1.11% | 96 | 0.744 | 0.602±0.152 | 0.767 | 0.529 | 0.833 | 0.769±0.168 |
| C | 45 | 1.56% | 95 | 0.466 | 0.385±0.082 | 0.354 | 0.150 | 0.201 | 0.173±0.002 |
| D | 51 | 1.77% | 96 | 0.332 | 0.322±0.011 | 0.141 | 0.218 | 0.194 | 0.144±0.002 |
| E | 45 | 1.56% | 96 | 0.188 | 0.179±0.036 | 0.125 | 0.251 | 0.164 | 0.170±0.006 |
| F | 31 | 1.08% | 96 | 0.372 | 0.336±0.040 | 0.131 | 0.374 | 0.191 | 0.223±0.018 |
| G | 20 | 0.69% | 133 | 0.808 | 0.636±0.150 | 0.373 | 0.713 | 0.933 | 0.933±0.000 |
| H | 24 | 0.83% | 78 | 0.682 | 0.557±0.139 | 0.197 | 0.477 | 1.000 | 1.000±0.000 |
| I | 20 | 0.69% | 121 | 0.785 | 0.676±0.097 | 0.376 | 0.673 | 0.945 | 0.933±0.000 |
| J | 18 | 0.63% | 245 | 0.858 | 0.793±0.057 | 0.229 | 0.754 | 0.930 | 0.927±0.004 |

A–F (seasonal in the EON description) have mean labelled rate 1.37%; G–J (stochastic) have 0.71%. Spearman correlation of `n_anom` with Isolation Forest seed-0 VUS-PR is -0.82. G–J also have fewer labelled points, so a seasonal-versus-stochastic cause is not identified from this table alone.

**Table 6.** Uniform random scores, five draws, native window. VUS-PR here is not point prevalence: a longer buffer lifts the chance level (J, window 245, random 0.129; H, window 78, random 0.043). Mean random VUS-PR over KPIs: 0.086.

| KPI | random | IF seed 0 - random |
| --- | ---: | ---: |
| A | 0.103 | 0.047 |
| B | 0.073 | 0.671 |
| C | 0.103 | 0.363 |
| D | 0.115 | 0.217 |
| E | 0.090 | 0.098 |
| F | 0.068 | 0.304 |
| G | 0.072 | 0.736 |
| H | 0.043 | 0.639 |
| I | 0.062 | 0.723 |
| J | 0.129 | 0.729 |

After subtracting the random reference, A and E remain close to chance for Isolation Forest seed 0; G–J remain far above it. The A–F versus G–J split in Table 5 is not only the labelled rate.

**Window.** The same detector scores were re-evaluated at `slidingWindow` 96 (one day) and 192 (two days). Compact MTAD-GAT was not re-scored. Mean absolute change versus native: 0.021 at 96, 0.095 at 192. A–F native windows are already 95–96, so the 96 column matches native there. Window 192 raises A–F for every detector in this table. Isolation Forest's mean over 10 KPIs goes from 0.539 (native) to 0.659 (192). KPI J PCA drops from 0.754 (native 245) to 0.486 (window 96). At window 192 the classical order is Isolation Forest 0.659, ATH 0.596, PCA 0.587, LOF 0.330; native order was ATH 0.553, Isolation Forest 0.539, PCA 0.436, LOF 0.285. A method gap at one window can be a property of the buffer.

**Table 7.** Mean VUS-PR over 10 KPIs at three metric windows. Same scores; only `get_metrics(..., slidingWindow=)` changes.

| detector | native | 96 | 192 |
| --- | ---: | ---: | ---: |
| Isolation Forest (seed 0) | 0.539 | 0.518 | 0.659 |
| LOF | 0.285 | 0.281 | 0.330 |
| PCA | 0.436 | 0.402 | 0.587 |
| ATH-ZScore | 0.553 | 0.551 | 0.596 |

ATH point-F1 on this Z-Score path is 0.557 (mean over KPIs). Isaac and Sharma Table I reports mean F1 0.803 for QBSD+Z-Score. Forecaster, threshold path, and headline metric differ; 0.557 is not a reproduction of Table I.

## 6. What transfers, and what does not

These are observations on the two logs above.

The scoring protocol can be reused on a new corpus if the package version is pinned. LOF under PyPI TSB-AD==1.5 recovered the GitHub column; Isolation Forest and PCA recovered it only after replaying `f2bf6b3`, which the maintainers confirmed as the CSV's origin. Comparing a 1.5 Isolation Forest run with a published 2024 table cell is a comparison of two detectors.

A pooled mean hides the source split. On TSB-AD-M, PCA's 0.431 is in large part Exathlon; GHL is near zero for every method in this set. On EON, A and E sit near the random reference while G–J do not. A single mean over either corpus hides that split.

Seed and the VUS window can move VUS-PR by more than the gap among Isolation Forest seed 0, compact MTAD-GAT, and ATH on EON. Isolation Forest seed 0 versus the three-seed mean is 0.073 on the pooled figure; window 192 versus native is 0.120 for Isolation Forest. Table 7 does not include compact MTAD-GAT; the order change at window 192 is among the classical detectors only. Those three methods are not ordered by a pooled mean on ten dependent series.

LOF is the weakest of the four detectors in the unweighted TSB-AD-M table and the weakest on EON. That fragment repeats. PCA as the usual winner on TSB-AD-M does not: on EON, PCA (0.436) sits below Isolation Forest seed 0 (0.539) and ATH (0.553). Winner counts (PCA 80 of 173 on TSB-AD-M) are not a statement about cell KPI.

Optimal_Multi hyperparameters do not carry over. EON is univariate and uses Optimal_Uni (`n_estimators=200`, not 25). Compact MTAD-GAT here is our code, 20 epochs, one hyperparameter set; it is not C-MTAD-GAT (Malacarne et al.) and is not ranked against Isolation Forest. ATH-ZScore is not QBSD+Z-Score. TELCO is not in either log.

## 7. Limitations

EON1-Cell-U is synthetic. Expert similarity to real cell KPI is the authors' claim, not a measurement in this note. Ten series from one generator are a weak sample; they are not a substitute for TELCO or for a live network.

TSB-AD-M is 173 of 180 Eval files. The seven exclusions are the large files, not a random tail. Series inside a source family are dependent; n=173 Wilcoxon p-values overstate that.

One metric window is the native `find_length_rank` value. Table 7 shows that another round number (192) changes both levels and the classical order; compact MTAD-GAT was not re-scored at 96 or 192. One hyperparameter dictionary per method, taken from TSB-AD, is used throughout. No search was run on EON.

ATH is Z-Score plus Algorithm 1, not the original QBSD implementation. Compact MTAD-GAT is not the official MTAD-GAT or C-MTAD-GAT code; on EON the feature graph is unused. The PCA disagreement with the maintainers on `057_SMD` under PyPI TSB-AD==1.5 is unresolved.

## 8. Reproduction

This note: doi:[10.5281/zenodo.25277664](https://doi.org/10.5281/zenodo.25277664) (concept [10.5281/zenodo.25277663](https://doi.org/10.5281/zenodo.25277663)). Code and metric tables (no EON CSV, no TSB-AD zip):

- <https://github.com/ormollef/telco-kpi-anomaly-benchmark> tag **v0.2.0**. Concept DOI [10.5281/zenodo.24918580](https://doi.org/10.5281/zenodo.24918580); v0.1.1 version DOI [10.5281/zenodo.24918581](https://doi.org/10.5281/zenodo.24918581).
- <https://github.com/ormollef/eon-kpi-anomaly-benchmark> tag **v0.1.1**. Download EON1-Cell-U from [EricssonResearch/eon](https://github.com/EricssonResearch/eon) into `data/raw/` (`eon-ad download`). Follow the stricter of CC BY-ND / CC BY-NC-ND; do not commit the CSV.

Each repository has `environment.yml` and `./reproduce.sh` (Python 3.11). Pin **PyPI TSB-AD==1.5**. Isolation Forest comparisons against the GitHub CSV need the `f2bf6b3` replay script in the first repository, not the 1.5 wrapper. Per-source tables: `results/our_runs_v02_by_source.md`. EON per-KPI, window, and random tables: `results/per_kpi.md`, `results/window_sensitivity.md`, `results/random_baseline.md`.

An AI coding assistant was used while writing code and documentation. The listed author is solely responsible for the content. AI tools are not co-authors.

## References

1. Q. Liu and J. Paparrizos. The Elephant in the Room: Towards A Reliable Time-Series Anomaly Detection Benchmark. NeurIPS 2024, Datasets and Benchmarks Track. https://github.com/thedatumorg/TSB-AD

2. J. Paparrizos, P. Boniol, T. Palpanas, R. S. Tsay, A. Elmore, and M. J. Franklin. Volume Under the Surface: A New Accuracy Evaluation Measure for Time-Series Anomaly Detection. PVLDB, 15(11):2774-2787, 2022. doi:10.14778/3551793.3551830

3. E. R. H. P. Isaac and A. Sharma. Adaptive Thresholding Heuristic for KPI Anomaly Detection. COMSNETS 2024. doi:10.1109/COMSNETS59351.2024.10427016. arXiv:2308.10504

4. Ericsson Research. Ericsson Outlier Nexus (EON). https://github.com/EricssonResearch/eon

5. H. Zhao et al. Multivariate Time-Series Anomaly Detection via Graph Attention Network. ICDM 2020.

6. S. Malacarne, E. Hoel-Høiseth, E. Aune, D. Z. Biró, and M. Ruocco. Scalable Context-Aware Graph Attention for Unsupervised Anomaly Detection in Large-Scale Mobile Networks. arXiv:2605.00482, 2026.

7. G. García González et al. TELCO. IEEE DataPort. doi:10.21227/skpg-0539. Login required; not used in this report.

8. TSB-AD maintainers. Issue #97 and pull request #100. https://github.com/thedatumorg/TSB-AD/issues/97

9. A. Zhizhkov. telco-kpi-anomaly-benchmark v0.2.0. doi:10.5281/zenodo.24918580

10. A. Zhizhkov. eon-kpi-anomaly-benchmark v0.1.1. https://github.com/ormollef/eon-kpi-anomaly-benchmark

11. A. Zhizhkov. Do general TSAD benchmarks transfer to telecom KPIs? Technical report, 2026. doi:10.5281/zenodo.25277664
