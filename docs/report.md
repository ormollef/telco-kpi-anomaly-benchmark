# A Reproducible Open-Data Check of Anomaly Detectors for Telco KPI Series

**telco-kpi-anomaly-benchmark v0.2.0** — technical report (not a new method).
2026-12-15. MIT license. Concept DOI: 10.5281/zenodo.24918580 (v0.1.1
version DOI: 10.5281/zenodo.24918581; v0.2.0 version DOI follows the GitHub
Release in a later commit). No telco KPI series are scored here yet. TELCO
remains future work.

## Abstract

We package a one-command reproduction of three classical multivariate anomaly
detectors (Isolation Forest, LOF, PCA) on **26 of 180** TSB-AD-M Eval series
(MSL, SMAP, TAO), using the official TSB-AD scoring protocol and VUS-PR. Two
protocol checks are positive. LOF matches the current GitHub CSV (MAE 0.013,
Spearman 0.986). An earlier global VUS buffer of 100, instead of the
per-series `find_length_rank` window in `Run_Detector_M.py`, was the cause of
a large TAO discrepancy; that is a protocol bug, not a property of the data.
Under PyPI TSB-AD==1.5, IForest and PCA disagree with that CSV (MAE 0.279
and 0.185). Pinning sklearn to 1.3.2 leaves the IForest VUS-PR table
identical to within floating-point tolerance; sklearn version is ruled out
for that gap. Replaying the pre-`684d383` detectors (no multivariate
`Window.convert`; IForest `zscore` on axis 1) is **consistent with** the
GitHub CSV on these 26 files (PCA MAE 0.005; IForest MAE 1.35×10⁻¹⁶;
Python 3.11, scikit-learn 1.9.1, numpy 1.26.4, PyPI TSB-AD==1.5). Other
equivalent code paths are not ruled out. A later 173-file log (tag v0.2.0)
repeats the pattern: LOF MAE 0.0052; `f2bf6b3` IForest MAE 1.39×10⁻¹⁶. On
`057_SMD` under PyPI TSB-AD==1.5, IForest and LOF match the maintainers;
PCA VUS-PR is 0.5141 vs their 0.3923 (cause not asserted). Compact
MTAD-GAT, after hyperparameters on Tuning, was scored on the same 26 files
× 3 seeds: mean VUS-PR 0.404, **median 0.214**. Paired comparisons are
**our runs** using PyPI TSB-AD==1.5 IForest, not the GitHub table and not
the ≤2024 replay. TELCO remains behind IEEE DataPort login and a paid
subscription.

## 1. Problem

C-MTAD-GAT (Malacarne et al., arXiv 2605.00482) reports unsupervised anomaly
detection on a live mobile-network KPI benchmark (TELCO) and compares against
MTAD-GAT and DC-VAE. Official C-MTAD-GAT code was not found. A fair first
step is not a new architecture; it is a pipeline that (i) runs published
baselines under a published protocol, (ii) says clearly when a dataset is
unavailable, and (iii) refuses to rank an under-trained neural model.

This report is that pipeline at v0.2.0.

## 2. Data

### 2.1 TSB-AD-M Eval subset (used)

Liu and Paparrizos (NeurIPS 2024) released TSB-AD: 1070 series, univariate and
multivariate, with VUS-PR as the headline metric. We take 26 files from the
multivariate Eval list (`TSB-AD-M-Eva.csv`): 14 MSL, 8 SMAP, 4 TAO, listed in
`configs/tsb_ad_m_eval_subset.txt`. The selection is deliberate and biased
toward series a laptop can finish (roughly 1k–10k timesteps, 3–55 dimensions).
We skip MITDB, GHL, OPP (248 dimensions), SWaT, PSM, Genesis, and most SMD.

Because of that bias, **subset averages are not leaderboard averages**. On the
full 180-file published table the means are IForest 0.203, LOF 0.139, PCA
0.310. On *this* 26-file slice they are IForest 0.280, LOF 0.200, PCA 0.259
— TAO is easy for all three detectors and is over-represented. Sanity checks
are per-file against the published table, not against the 180-file means.

Raw CSVs are downloaded from https://www.thedatum.org/datasets/TSB-AD-M.zip
and are not committed. Only listed members of the zip are extracted.

Hyperparameter search for the neural model uses a disjoint laptop-sized slice
of the official Tuning list (`TSB-AD-M-Tuning.csv`), in
`configs/tsb_ad_m_tuning_subset.txt`. Eval files are not used to choose
window or GRU width.

### 2.2 TELCO (not used; future work)

TELCO (García González et al., IEEE TNSM 2023 / DataPort 2023) is twelve
five-minute KPIs from a mobile ISP, January–July 2021, with NOC labels and
fixed splits (Jan–Mar / April / May–Jul). Malacarne et al. use it as the
public comparison set. The DataPort page
(https://ieee-dataport.org/documents/telco, DOI 10.21227/skpg-0539) shows the
zips (data 4.64 MB, labels 169 KB) under Creative Commons Attribution, but the
download control is **LOGIN TO ACCESS DATASET FILES**. dblp lists the record
as `access: closed`. IEEE DataPort individual subscriptions are paid ($40 per
month as of 2026-11); a free IEEE account does not unlock every dataset.

This repository **does not pay** for access. TELCO is **future work**. If a
subscription is used later, DataPort terms often forbid redistribution: the
repository would keep a loader only and would not commit the CSVs. The loader
in `src/telco_ad/data/loaders.py` is ready for

```
data/raw/telco/data_{train,val,test}.csv
data/raw/telco/labels_{train,val,test}.csv
```

Until those files are present, Tables VI and VIII of Malacarne et al. are
copied, not reproduced. A synthetic TELCO-shaped series exists only as a
loader smoke test and is labelled `synthetic_TELCO_shape`.

### 2.3 Other named sources

COOPER (Hugging Face `sincerelin/COOPER`, Apache-2.0) is an optional synthetic
5G PM dump. Direct parquet URLs we tried earlier were empty (15-byte
placeholders). `huggingface_hub.snapshot_download` retrieves the real files
(`dataset/train_data.csv`, `dataset/test_data.csv`). There are **no official
anomaly labels**. Injecting synthetic spikes would be a separate experiment
with artificial labels; it is not part of v0.1. cellularX: no public dump
was verified.

## 3. Protocol and metrics

### 3.1 Official TSB-AD-M protocol (primary)

We follow the official TSB-AD-M protocol: full-length series, Optimal_Multi
hyperparameters, min-max score normalization to [0, 1], and VUS-PR computed
via `get_metrics`, with the metric's sliding-window parameter set by
`find_length_rank` on channel 0. Two distinct window parameters are involved
and should not be confused: (i) the feature window (100) used internally by
IForest and PCA in PyPI TSB-AD==1.5, and (ii) the ACF-based window of the series
used as the metric's buffer. Seed 0 is used when comparing against the
published table because it is the default `random_state` on the TSB-AD
IForest class (verified in `__init__` at be4f095 and in package 1.5); all
other seeds are reported separately. LOF and PCA are treated as
deterministic.

Constructed instances (not inferred from the LOF match): IForest
`n_estimators=25`, `max_features=0.8`, `random_state=0`; PCA
`n_components=0.25`. These equal `Optimal_Multi_algo_HP_dict` in PyPI TSB-AD==1.5.
`slidingWindow` is not in that dict; 100 (IForest/PCA) and 1 (LOF) are
wrapper defaults. Dump: `results/sklearn_snapshot/applied_hparams.json`.

### 3.2 Why VUS-PR

Point-adjusted F1 is known to be optimistic on long events. VUS-PR integrates
PR-AUC over a buffer around anomaly boundaries (Paparrizos et al.; used as
primary in TSB-AD). Affiliation F1, as used on TELCO, is even more forgiving:
a detector that flags every timestamp still scores around 0.67 per feature in
Malacarne et al. We report affiliation only as a secondary column and do not
use it to rank methods here.

### 3.3 Compact MTAD-GAT (not ranked)

We reimplement MTAD-GAT (Zhao et al., ICDM 2020): 1-D convolution, feature and
temporal GATv2, GRU, forecast + reconstruction heads. Optional hour/weekday
context is injected with a FiLM-style modulation. Architecture was
cross-checked against ML4ITS/mtad-gat-pytorch; it is not a source dump and it
is not official C-MTAD-GAT.

Hyperparameters (window, GRU width) are chosen on the Tuning subset, then
frozen for Eval. Training-loss curves are stored in CSV and are **not** a
detection metric. Eval reports mean, median, and the per-series distribution
(§5.2). That table is still not a ranking against IForest/LOF/PCA.

## 4. Validation of the evaluation protocol

This section is the v0.1 claim. It does not depend on TELCO or on MTAD-GAT.

### 4.1 LOF recovers the published column

On the 26 Eval files, Python 3.11, PyPI TSB-AD==1.5, sklearn 1.9.1:

| Detector | Mean VUS-PR (ours) | Mean VUS-PR (published, same 26) | MAE | Spearman |
|----------|--------------------|----------------------------------|-----|----------|
| LOF | 0.204 | 0.200 | 0.013 | 0.986 |
| IForest (seed 0) | 0.450 | 0.280 | 0.279 | 0.394 |
| PCA | 0.340 | 0.259 | 0.185 | 0.647 |

LOF MAE 0.013 and Spearman 0.986 are the protocol check: same files,
`Optimal_Multi` HPs, full-series scores, `get_metrics` with
`find_length_rank` on channel 0. On the four TAO series the LOF match is
exact (MAE ~0). IForest and PCA use those same wrappers and still disagree
with the 2024 table. That residual is **not** evidence that the split or the
metric window is wrong; LOF would have broken too.

MAE by source (IForest at seed 0, sklearn 1.9.1):

| Source | n | LOF MAE | IForest MAE | PCA MAE |
|--------|---|---------|-------------|--------|
| MSL | 14 | 0.020 | 0.268 | 0.196 |
| SMAP | 8 | 0.009 | 0.289 | 0.124 |
| TAO | 4 | ~0 | 0.294 | 0.267 |

### 4.2 TAO and the VUS buffer

An earlier draft of this pipeline passed a **global** `slidingWindow=100` into
`get_metrics`. That is not what `Run_Detector_M.py` does. The official script
sets

```
slidingWindow = find_length_rank(data[:,0].reshape(-1, 1), rank=1)
```

per series. With a fixed buffer of 100, LOF on TAO 118 was about 0.77 against
a published 0.35 (point anomalies; a 100-step buffer is the wrong length).
After switching to the per-series ACF window, TAO LOF matches the published
column. The discrepancy was a **protocol bug** (fixed VUS buffer), not a
property of TAO. Per-file tables: `results/tsb_ad_m_vs_published.csv`.

### 4.3 sklearn 1.3.2 — ruled out for the PyPI TSB-AD==1.5 gap

IForest MAE 0.28 and PCA MAE 0.18 on sklearn 1.9.1 under PyPI TSB-AD==1.5 are
large. PCA is almost deterministic, so sklearn *version* was a plausible
cause: TSB-AD commit `be4f095` (2024-07-19) pins `scikit_learn==1.3.2`;
later commits loosened this to `scikit-learn>=1.3.2`.

We created a **separate** interpreter (`.venv-sklearn132`, Python 3.11.18,
`scikit-learn==1.3.2`, `scipy==1.13.1`, `numpy==1.26.4`, PyPI TSB-AD==1.5) and
re-ran IForest (seed 0) and PCA on the **same 26 files** with the same
wrappers and HPs (`scripts/sklearn_snapshot_eval.py`).

| Detector | MAE, sklearn 1.9.1 | MAE, sklearn 1.3.2 |
|----------|--------------------|--------------------|
| IForest | 0.278565 | 0.278565 |
| PCA | 0.184726 | 0.184560 |

IForest MAE is identical to within floating-point tolerance (difference
< 1e-16). That is identity of the **VUS-PR table**, not a comparison of
IsolationForest decision-score vectors. PCA MAE moves by less than 0.0002.
sklearn version is ruled out for the PyPI TSB-AD==1.5 discrepancy.

### 4.4 Remaining candidates

Checked on **26 of 180** TSB-AD-M Eval files (MSL, SMAP, TAO), not the full
list. Full table: `results/sklearn_snapshot/exclusion_checklist.csv`.
Replay environment: Python 3.11, scikit-learn 1.9.1, numpy 1.26.4,
scipy 1.17.1, PyPI TSB-AD==1.5. Command:
`scripts/replay_2024_windowing.py --iforest-zscore`.

**1. Dataset files.** We have no author checksums for the series files. The
replay below matches the current GitHub CSV to 1e-16 on all 26 scored files,
which is consistent with our copies matching those used to produce it. We
cannot say more about the 2024 data dump or the table in the paper. Hashes
of our 26 files: `eval_file_sha256.csv`.

**2. Origin of the published table.** Our reference is the current TSB-AD
repository CSV
(`benchmark_exp/benchmark_eval_results/multi_mergedTable_VUS-PR.csv`).
Correspondence with the table in the paper was not checked. On these 26
files the IForest / LOF / PCA columns match that CSV with max absolute
difference 0. The paper’s PDF reports 180-file *means*, not this per-file
table.

**3. Hyperparameters — checked on constructed instances, not inferred from
LOF.** Printed IForest: `n_estimators=25`, `max_features=0.8`,
`random_state=0`. Printed PCA (`run_PCA`): `n_components=0.25`. These equal
`Optimal_Multi` in PyPI TSB-AD==1.5 (`applied_hparams.json`). At `be4f095`
(2024-07-19) Optimal_Multi was different. Current values date from
`f2bf6b3` (2024-11-06). LOF matching the GitHub CSV is consistent with that
CSV having been produced with the later LOF HPs, not the July 2024 dict.

**4. Remaining dependencies.** sklearn 1.3.2 vs 1.9.1: ruled out for IForest
on the 1.5 path (§4.3). numpy/scipy as the 0.18 PCA gap: ruled out (PCA MAE
moved by 0.00017). pyod: not imported at runtime.

**5. Number of runs and seed — not explained by the spread over 3 seeds.**
On the PyPI TSB-AD==1.5 path, seeds `{0, 42, 123}` give MAE 0.279 / 0.261 / 0.266;
the mean of those three is still MAE 0.268. A larger number of runs is not
tested.

**6. Detector source (leading reconstruction).** `git diff` `f2bf6b3`
(2024-11-06) / `be4f095` (2024-07-19) vs `684d383` (2025-01-17) on
`IForest.py`, `PCA.py`, and `model_wrapper.py`:

- `random_state` default is 0 in both.
- Wrapper before `684d383`: `run_IForest(..., sub=False)` so
  `Window.convert` does not run (`n_features==1 and self.sub`).
- `684d383`: always `Window.convert`; wrapper drops `sub=False`.
- `f2bf6b3`: IForest `normalize=True`, `zscore(X, axis=1, ddof=1)` on the
  unwindowed matrix.
- Later: `a79f315` zscore after windowing; `9179dee` switches multivariate
  zscore to axis=0.

Skip-window only (no zscore) matched the GitHub PCA column on these 26
files (MAE 0.0049, Spearman 0.990) and cuts IForest MAE from 0.279 to 0.073.
Skip-window plus the f2bf6b3 zscore matched the GitHub IForest column:
MAE **1.35×10⁻¹⁶**, Spearman 1.0
(`iforest_f2bf6b3_nowindow_zscore.csv`). TSB-AD maintainers confirmed that
path on issue #97; see below.

On `008_MSL`, skip-window without zscore is noisy (12 seeds, std 0.134,
range 0.198–0.563) and **did not reach** the published 0.875 in those 12
seeds. The same file with zscore axis=1: seed 0 matches (ae=0); 12-seed std
0.0055. The 0.073 leftover was an incomplete replay (missing zscore), not
seed noise in those 12 runs.

**Summary.** sklearn version is ruled out for the 1.5-path gap. IForest/PCA
HPs were read from instances. Three-seed averaging does not explain MAE
0.28 on the 1.5 path. Our reference is the current GitHub CSV, not the
paper PDF. TSB-AD maintainers later **confirmed** that provenance
([issue #97](https://github.com/thedatumorg/TSB-AD/issues/97)); the CSV
was not regenerated after the detector code changed. That is table
provenance, not a confirmed error in the benchmark.

**Maintainer reply (TSB-AD#97, 2026-12-10) and 173-file replay.**
[zibranxo](https://github.com/thedatumorg/TSB-AD/issues/97#issuecomment-7598610226)
confirmed the reconstruction: `multi_mergedTable_VUS-PR.csv` was uploaded in
`35ba9c3` (re-serialized in `82484f0`) and those baseline columns were not
regenerated. At upload, IForest/PCA/LOF matched `f2bf6b3`: `sub=False`
skipped `Window.convert` on multivariate input; IForest/LOF used
`zscore(..., axis=1, ddof=1)`; PCA used `StandardScaler` without `zscore`;
`Optimal_Multi` HPs are the same as today. Two later changes moved the
code without updating the CSV: `684d383`+`6342f12` (package 1.5) dropped
`sub=False`, defaulted `run_IForest`/`run_PCA` to `slidingWindow=100`, and
added `zscore` to PCA; `9179dee` (PR
[#79](https://github.com/thedatumorg/TSB-AD/pull/79)) switched multivariate
zscore to `axis=0, ddof=0`, so LOF on `main` also diverges. Our LOF match
is for **PyPI TSB-AD==1.5**, not `main`. The issue comment still says
`<PR_URL>`; the docs change that references #97 is
[PR #100](https://github.com/thedatumorg/TSB-AD/pull/100). Follow-up text:
`docs/tsb_ad_issue97_followup.md`. Screenshot:
`docs/screenshots/tsb_ad_issue97_comment.png`.

The 173-file replay (`scripts/replay_2024_windowing.py --both --eval-list
configs/tsb_ad_m_eval_v02.txt`; finished 2026-12-12 14:46) extends the 26-file
check. IForest (no window, zscore axis=1): MAE **1.39×10⁻¹⁶**, Spearman 1.0,
all 173 files ae < 10⁻¹². Skip-window PCA (still the PyPI TSB-AD==1.5 detector, which
has the extra zscore): MAE **0.0041**, Spearman 0.997; 104/173 agree to
10⁻¹². The leftover is the `6342f12` zscore vs the CSV’s StandardScaler,
not a second windowing effect.

On `057_SMD` the maintainer’s numbers are VUS-PR. Our f2bf6b3-path values
match theirs to 16 decimals. PyPI TSB-AD==1.5 IForest (seed 0), recomputed
on the same file, matches to 16 decimals. Our PCA under PyPI TSB-AD==1.5
(`run_PCA`, always `Window.convert`,
`Optimal_Multi`) is **0.51414**, not their quoted PyPI TSB-AD==1.5 PCA
**0.39230**. We did not run `main`. Independent check, not a new claim
about the benchmark; cause not asserted:

| Path | IForest | LOF | PCA |
|------|---------|-----|-----|
| f2bf6b3 (theirs / ours) | 0.1046631660276051 | 0.0522205486252020 | 0.2396796282811127 |
| PyPI TSB-AD==1.5 (theirs / ours) | 0.1021908464119747 | (CSV / PyPI TSB-AD==1.5) 0.05222 | theirs 0.39230 / ours 0.51414 |
| main (theirs only) | 0.31046 | 0.08840 | 0.51455 |

Tables:
`results/sklearn_snapshot/iforest_f2bf6b3_nowindow_zscore_v02.csv`,
`results/sklearn_snapshot/pca_be4f095_windowing_v02.csv`,
`results/replay_2024_v02_vs_published.md`.

## 5. Results

### 5.1 Isolation Forest seeds

IForest is stochastic. Over `{0, 42, 123}` the mean per-file standard
deviation is 0.033; the **median** per-file std is 0.018; the maximum is
0.195 on `148_SMAP` (0.187 on `150_SMAP`). Averaging those standard
deviations hides the two unstable SMAP series. Seed 0 is the TSB-AD class
default and is the number compared to the published table. A single seed-42
run is not a result. See `results/tsb_ad_m_eval_mean_std.csv`.

### 5.2 Compact MTAD-GAT, and our-run comparison

Hyperparameters were chosen on six laptop-sized **Tuning** files (MSL 004/011,
TAO 120/126, SMAP 149/164), grid `{window: 32, 64} × {gru_hidden: 64}`,
10 epochs, seed 0 — not on Eval. Median VUS-PR on Tuning is 0.192 (window 32)
vs 0.203 (window 64). Frozen HPs: **window 64, GRU 64**. The margin is small;
Tuning VUS-PR still spans about 0.018 to ~1.0.

Eval: the same 26 files as §4, seeds `{0, 42, 123}`, 20 epochs, official
full-series VUS-PR. 78 runs. Train-loss is in `results/neural_eval.csv` only
and is not a detection metric.

| | Mean | Median | Q25 | Q75 | Min | Max |
|--|------|--------|-----|-----|-----|-----|
| VUS-PR (78 runs) | 0.404 | **0.214** | 0.086 | 0.688 | 0.015 | 1.000 |

By source (over runs):

| Source | n series | Mean | Median | Min | Max |
|--------|----------|------|--------|-----|-----|
| MSL | 14 | 0.357 | 0.213 | 0.015 | 0.996 |
| SMAP | 8 | 0.189 | 0.129 | 0.018 | 0.673 |
| TAO | 4 | 0.999 | 1.000 | 0.998 | 1.000 |

The mean is pulled up by four TAO series that saturate for this model. The
median, 0.214, is the more honest centre. An earlier two-series smoke (MSL
002 ≈ 0.20, MSL 008 ≈ 0.93) sits inside this spread; their average was never
a result. Per-series seed std is usually small (many MSL files < 0.01). The
largest is 0.074 on SMAP 146. Per-series table: `results/neural_eval.md`.

#### Our runs, not the TSB-AD table

IForest in this comparison is **PyPI TSB-AD==1.5** (always `Window.convert` on
multivariate input). PCA is likewise PyPI TSB-AD==1.5. Those PyPI TSB-AD==1.5 columns do not
match the GitHub table (§4.1). The comparison is therefore **our runs** on
the same 26 files under the same protocol, not a comparison with published
TSB-AD numbers. IForest is the per-file mean over seeds `{0, 42, 123}`;
MTAD-GAT likewise; LOF and PCA are single runs. An extra column,
**IForest ≤2024**, is the pre-`684d383` replay used only to check the GitHub
CSV; it is **not** in the Wilcoxon tests or in the winner counts.

Per-source means:

| Source | IForest (1.5) | IForest ≤2024 (CSV check only) | LOF | PCA (1.5) | MTAD-GAT |
|--------|---------------|--------------------------------|-----|-----------|----------|
| MSL | 0.454 | 0.212 | 0.144 | 0.309 | 0.357 |
| SMAP | 0.332 | 0.086 | 0.056 | 0.199 | 0.189 |
| TAO | 0.612 | 0.905 | 0.709 | 0.732 | 0.999 |

Per-series winner (highest our-run VUS-PR): MTAD-GAT 11, IForest 9, PCA 6,
LOF 0. All four TAO series go to MTAD-GAT. MSL is mixed (IForest 6,
MTAD-GAT 5, PCA 3). SMAP is mixed (IForest 3, PCA 3, MTAD-GAT 2). Table:
`results/our_runs_per_series.csv`.

Two-sided Wilcoxon signed-rank test on the 26 paired per-series means,
with Holm correction over the three MTAD-GAT pairs
(`results/our_runs_wilcoxon.csv`):

| Pair | median(a−b) | p (raw) | p (Holm) | a wins | b wins |
|------|-------------|---------|----------|--------|--------|
| MTAD-GAT vs IForest (PyPI TSB-AD==1.5) | −0.087 | 0.58 | **0.71** | 12 | 14 |
| MTAD-GAT vs LOF | +0.114 | 6.2×10⁻⁶ | **1.9×10⁻⁵** | 24 | 2 |
| MTAD-GAT vs PCA (PyPI TSB-AD==1.5) | +0.047 | 0.35 | **0.71** | 17 | 9 |

After Holm, MTAD-GAT vs IForest (p=0.58, Holm 0.71) and vs PCA (p=0.35,
Holm 0.71) remain non-significant; vs LOF (p=6.2×10⁻⁶, Holm 1.9×10⁻⁵)
remains significant. That is not a claim that “MTAD-GAT is better” or
“worse”: 26 files, several series are dependent (the four TAO series all
score near 1.0), one hyperparameter set, 20 epochs, Tuning on six
laptop-sized series. The useful fact is the heterogeneity (TAO vs SMAP),
not a ranking.

### 5.3 TELCO / C-MTAD-GAT

Not run. Copied Macro affiliation F1 from Malacarne et al., Table VI:
DC-VAE 0.663, MTAD-GAT 0.430, β-MTAD-GAT 0.647, C-MTAD-GAT 0.690. Copied
Macro pointwise F1, Table VIII: DC-VAE 0.134, MTAD-GAT 0.052, β-MTAD-GAT
0.120, C-MTAD-GAT 0.160. Our column is empty (`ours_available=False`).

### 5.4 v0.2.0: 173 of 180 Eval files

The v0.1.1 subset is unchanged. Tag **v0.2.0** scored **173 of 180** Eval
files (`configs/tsb_ad_m_eval_v02.txt`; eval commit `a0ac185`; recorded
`5cd5aaa`). IForest/LOF/PCA finished 2026-12-09 01:06; compact MTAD-GAT
(same Tuning HPs, 20 epochs, seeds `{0,42,123}`) finished 2026-12-09 12:13.
Tables: `results/tsb_ad_m_eval_v02.csv`, `results/neural_eval_v02.csv`,
`results/our_runs_v02_summary.md`. No telco KPI series are in this log.

**Coverage.** 173/180 is not a uniform subsample. Seven files ≥50 MB were
skipped. CreditCard (1/1) and PSM (1/1) are missing entirely; CATSv2 keeps
1 of 5; SWaT keeps 1 of 2. Full table:
`results/eval_v02_coverage_by_source.md`.

Vs the GitHub CSV on these 173 files (IForest seed 0): LOF MAE **0.0052**,
Spearman **0.989**. IForest MAE 0.126, PCA MAE 0.159 — fail under PyPI
TSB-AD==1.5, same gap as §4.4. The f2bf6b3 replay on these 173 files is in
§4.4: IForest MAE 1.39×10⁻¹⁶; skip-window PCA MAE 0.0041. TSB-AD#97
confirmed the CSV is that older path; PR #100 documents it.

**By source (primary).** Unweighted means hide Exathlon (n=25, PCA mean
0.970, compact MTAD-GAT 0.910) and GHL (n=23, all medians ≤0.01). Series
**inside a source are not independent.** Overall seed-mean VUS-PR is
secondary: IForest 0.257, LOF 0.141, PCA 0.431, compact MTAD-GAT 0.350
(median 0.175). Per-series highest: PCA 80, MTAD-GAT 58, IForest 29, LOF 6.

| source | n | IForest mean / med | LOF mean / med | PCA mean / med | MTAD-GAT mean / med |
|--------|---|--------------------|----------------|----------------|---------------------|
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
| CATSv2 | 1 | 0.028 / 0.028 | 0.060 / 0.060 | 0.182 / 0.182 | 0.042 / 0.042 |
| Daphnet | 1 | 0.142 / 0.142 | 0.114 / 0.114 | 0.134 / 0.134 | 0.369 / 0.369 |
| GECCO | 1 | 0.034 / 0.034 | 0.130 / 0.130 | 0.097 / 0.097 | 0.030 / 0.030 |
| Genesis | 1 | 0.101 / 0.101 | 0.080 / 0.080 | 0.011 / 0.011 | 0.046 / 0.046 |
| SWaT | 1 | 0.308 / 0.308 | 0.164 / 0.164 | 0.225 / 0.225 | 0.486 / 0.486 |
| ALL (unweighted) | 173 | 0.257 / 0.184 | 0.141 / 0.086 | 0.431 / 0.340 | 0.350 / 0.175 |

CSV: `results/our_runs_v02_by_source.csv`.

**Pairwise tests.** Six Wilcoxon signed-rank tests in two Holm families of
three: `{IForest, LOF, PCA}` and compact MTAD-GAT vs each of those three.
Friedman–Nemenyi on four detectors is extra
(`results/our_runs_v02_friedman.md`). The 173 series come from 15 sources
and are not independent; Wilcoxon and series-level Friedman treat them as
independent and overstate significance. Source-level Friedman (15 family
means) has χ²=11.72, p=8.4×10⁻³; Nemenyi CD=1.21 separates LOF from PCA and
LOF from compact MTAD-GAT only. Compact MTAD-GAT vs IForest and vs PCA are
not separated at the source level.

Effect size sits next to p (paired median and Hodges–Lehmann of a−b), not a
method ranking. Compact MTAD-GAT vs PyPI TSB-AD==1.5:

| Pair | n | median(a−b) | Hodges–Lehmann | p Holm | wins (a–b) |
|------|---|-------------|----------------|--------|------------|
| MTAD-GAT vs IForest | 173 | +0.006 | +0.038 | 2.4×10⁻³ | 104–69 |
| MTAD-GAT vs LOF | 173 | +0.070 | +0.150 | 6.5×10⁻²¹ | 145–28 |
| MTAD-GAT vs PCA | 173 | −0.003 | −0.062 | 2.2×10⁻³ | 82–91 |

A Holm p of 10⁻³ with a median shift of 0.006 is a small stable offset on
173 paired rows, not a claim that one detector is better. Hyperparameters
remain asymmetric: classical methods use the TSB-AD table; compact
MTAD-GAT uses one set from a small Tuning subset and 20 epochs. Full
Wilcoxon: `results/our_runs_v02_wilcoxon.md`.

## 6. Limitations

(1) The tagged v0.1.1 slice is 26 of 180 series (MSL, SMAP, TAO). Tag
v0.2.0 scored 173 of 180. The seven exclusions ≥50 MB are not a random
tail: CreditCard and PSM are gone entirely, CATSv2 keeps 1 of 5, SWaT keeps
1 of 2 (`results/eval_v02_coverage_by_source.md`). Series inside a source
are not independent; n=173 Wilcoxon p-values overstate that.
(2) IForest and PCA do not match the GitHub CSV under **PyPI TSB-AD==1.5**
(sklearn 1.9.1, numpy 1.26.4). Maintainers confirmed on
[issue #97](https://github.com/thedatumorg/TSB-AD/issues/97) that the CSV
columns are the `f2bf6b3` detectors (`35ba9c3`): the table was not
regenerated. That is provenance, not a confirmed benchmark bug. On 173
files the f2bf6b3 IForest replay matches to MAE 1.39×10⁻¹⁶. Skip-window PCA
MAE 0.0041 is `StandardScaler` vs the 1.5 `zscore`. Method comparisons in
§5.2 and §5.4 use **PyPI TSB-AD==1.5**, not `main` (after `9179dee` / PR #79 even
LOF diverges from the CSV). On `057_SMD` under PyPI TSB-AD==1.5, PCA is
0.5141 vs the maintainers’ 0.3923; IForest and LOF matched. Cause not
asserted.
(3) We have no author checksums for the series files. The IForest replay
matches the current GitHub CSV to 1e-16 on 173 scored files. We cannot say
more about the 2024 data dump or the table in the paper.
(4) MTAD-GAT is our own compact implementation, not the C-MTAD-GAT of the
paper's authors; it uses one hyperparameter setting tuned on six Tuning
series and 20 epochs, and results hold only “in our setup”.
(5) TELCO is access-restricted (login and paid subscription), so no paper
results were reproduced; COOPER has no official anomaly labels and was not
used.

## 7. Reproducibility

```bash
conda create -p .conda python=3.11 -y
./reproduce.sh
```

Pinned packages: `environment.yml`, `requirements.lock.txt`. sklearn 1.3.2
snapshot (IForest/PCA only):

```bash
python3.11 -m venv .venv-sklearn132
.venv-sklearn132/bin/python -m pip install 'numpy>=1.24.3,<2' 'pandas>=2.0.3' \
  'scipy==1.13.1' 'TSB-AD==1.5' tqdm pyyaml statsmodels
.venv-sklearn132/bin/python -m pip install 'scikit-learn==1.3.2' --force-reinstall
.venv-sklearn132/bin/python scripts/sklearn_snapshot_eval.py
```

2024-style multivariate windowing replay:

```bash
.conda/bin/python scripts/replay_2024_windowing.py
```

Compact MTAD-GAT (Tuning, then 26 Eval × 3 seeds):

```bash
.conda/bin/python scripts/mtad_gat_eval.py
```

Python 3.10–3.12, `OMP_NUM_THREADS=1`. Eval and replay used **PyPI
TSB-AD==1.5** (not a git checkout of `main`), scikit-learn 1.9.1, numpy
1.26.4. Code is MIT (`LICENSE`). Dataset
licences and the TELCO access note are in `docs/licenses.md`. Cite Liu &
Paparrizos (TSB-AD, https://github.com/thedatumorg/TSB-AD), Zhao et al.
(MTAD-GAT), Malacarne et al. (C-MTAD-GAT), and García González et al.
(TELCO) — not this wrapper. See `CITATION.cff`. Dates and frozen numbers:
`docs/achievements.md`.

## 8. What remains after v0.2.0

v0.2.0 is tagged. Still open:

1. **Done.** [TSB-AD#97](https://github.com/thedatumorg/TSB-AD/issues/97)
   confirmed 2026-12-10; documentation in
   [PR #100](https://github.com/thedatumorg/TSB-AD/pull/100). 173-file replay
   in §4.4. Short follow-up comment: `docs/tsb_ad_issue97_followup.md`.
2. **Done as wording.** Treat PyPI TSB-AD==1.5 IForest/PCA as a different
   detector from the GitHub CSV (the CSV is `f2bf6b3` / `35ba9c3`). LOF on
   PyPI TSB-AD==1.5 still matches; LOF on `main` after `9179dee` does not.
3. TELCO remains future work unless licensed access is obtained. If it is,
   keep a loader only.
4. A larger neural budget (closer to Zhao et al. / the full Tuning list),
   still labelled “our runs”.
5. **Done.** 173 of 180 Eval files scored (`a0ac185`, recorded `5cd5aaa`);
   `f2bf6b3` replay finished 2026-12-12; tag **v0.2.0**. Zenodo version DOI
   for this tag is a follow-up commit (concept DOI unchanged). Full Tuning
   grid and an open labelled telco KPI set remain open.

## References

1. S. Malacarne et al., “Scalable Context-Aware Graph Attention for
   Unsupervised Anomaly Detection in Large-Scale Mobile Networks,”
   arXiv:2605.00482, 2026.
2. Q. Liu and J. Paparrizos, “The Elephant in the Room: Towards A Reliable
   Time-Series Anomaly Detection Benchmark,” NeurIPS, 2024. Code:
   https://github.com/thedatumorg/TSB-AD. PyPI TSB-AD==1.5. Commit
   `be4f095` (2024-07-19); multivariate windowing `684d383` (2025-01-17).
3. H. Zhao et al., “Multivariate Time-Series Anomaly Detection via Graph
   Attention Network,” ICDM, 2020.
4. G. García González et al., “One Model to Find Them All,” IEEE TNSM, 2023.
   Dataset: TELCO, IEEE DataPort DOI 10.21227/skpg-0539.
5. J. Paparrizos et al., volume-under-surface metrics for range-based time
   series anomaly detection (VUS-PR / VUS-ROC).
