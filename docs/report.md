# A Reproducible Open-Data Check of Anomaly Detectors for Telco KPI Series

**telco-kpi-anomaly-benchmark v0.1.0** — technical report (not a new method).
2026-11-30. MIT license. Tag `v0.1.0` is the snapshot to deposit on Zenodo;
this tree does not contain a DOI yet. v0.1 is the evaluation protocol plus
Isolation Forest / LOF / PCA, an excluded/not-excluded write-up of the
IForest/PCA discrepancy, and a compact MTAD-GAT log on the same 26 files
(mean, median, per-source, paired tests — labelled **our runs**, not a
ranking). TELCO belongs in v0.2.

## Abstract

We package a one-command reproduction of three classical multivariate anomaly
detectors (Isolation Forest, LOF, PCA) on a 26-series subset of the TSB-AD-M
Eval split, using the official TSB-AD scoring protocol and VUS-PR. Two
protocol checks are positive. LOF recovers the published column (MAE 0.013,
Spearman 0.986). An earlier global VUS buffer of 100, instead of the
per-series `find_length_rank` window in `Run_Detector_M.py`, was the cause of
a large TAO discrepancy; that is a protocol bug, not a property of the data.
Under TSB-AD 1.5, IForest and PCA still disagree with the 2024 table (MAE
0.279 and 0.185). Pinning sklearn to 1.3.2 leaves the IForest VUS-PR table
identical to working precision; sklearn version is **excluded**. Replaying
the 2024 detector rule that skipped `Window.convert` on multivariate input
recovers PCA (MAE 0.005, Spearman 0.990) and cuts IForest MAE from 0.279 to
0.073. That windowing change (commit `684d383`, 2025-01-17) is **not
excluded**. Compact MTAD-GAT, after hyperparameters on Tuning, was scored on
the same 26 Eval files × 3 seeds: mean VUS-PR 0.404, **median 0.214**. TAO
saturates near 1.0 and pulls the mean; several SMAP/MSL series sit below 0.1.
Paired comparisons against IForest/LOF/PCA on those 26 files are **our
runs**, not the published TSB-AD table. TELCO remains behind IEEE DataPort
login and a paid subscription; we do not pay for access.

## 1. Problem

C-MTAD-GAT (Malacarne et al., arXiv 2605.00482) reports unsupervised anomaly
detection on a live mobile-network KPI benchmark (TELCO) and compares against
MTAD-GAT and DC-VAE. Official C-MTAD-GAT code was not found. A fair first
step is not a new architecture; it is a pipeline that (i) runs published
baselines under a published protocol, (ii) says clearly when a dataset is
unavailable, and (iii) refuses to rank an under-trained neural model.

This report is that pipeline at v0.1.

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

Matching TSB-AD `benchmark_exp/Run_Detector_M.py` and
`Optimal_Multi_algo_HP_dict`:

- Unsupervised detectors score the **full** series (not the test split).
- Hyperparameters: IForest `n_estimators=25`, `max_features=0.8`,
  `slidingWindow=100`; LOF `n_neighbors=50`, `metric=euclidean`,
  `slidingWindow=1`; PCA `n_components=0.25`, `slidingWindow=100`.
- Scores are min-max scaled to `[0, 1]`.
- Metrics: `get_metrics(..., slidingWindow=find_length_rank(channel 0))`.
- Headline number: **VUS-PR**.

Two different `slidingWindow` values are in play and must not be mixed.

1. **Detector feature window.** IForest and PCA in TSB-AD 1.5 always call
   `Window(window=slidingWindow).convert(X)` before `IsolationForest` /
   `sklearn.decomposition.PCA`. For multivariate series that concatenates
   lags, so `n_estimators=25, max_features=0.8` is applied on a much wider
   feature matrix. `Optimal_Multi_algo_HP_dict` does not itself set
   `slidingWindow`; 100 is the wrapper default. LOF uses `slidingWindow=1`
   (no lag expansion).
2. **Metric buffer.** `get_metrics` uses `find_length_rank` on channel 0,
   per series. That is the VUS buffer, not the detector window.

The TSB-AD IForest wrapper does not expose `random_state` on the
`model_wrapper` helper; the class default is 0 and `n_jobs=1`. We instantiate
`TSB_AD.models.IForest.IForest` with `random_state ∈ {0, 42, 123}` and
`n_jobs=1`. **Seed 0** is the number compared to the published table. LOF and
PCA are treated as deterministic.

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

On the 26 Eval files, Python 3.11, TSB-AD 1.5, sklearn 1.9.1:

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

### 4.3 sklearn 1.3.2 — excluded (what “byte for byte” means)

IForest MAE 0.28 and PCA MAE 0.18 on sklearn 1.9.1 are large. PCA is almost
deterministic, so sklearn *version* was a plausible remaining cause: TSB-AD
commit `be4f095` (2024-07-19) pins `scikit_learn==1.3.2`; later commits
loosened this to `scikit-learn>=1.3.2`.

We created a **separate** interpreter (`.venv-sklearn132`, Python 3.11.18,
`scikit-learn==1.3.2`, `scipy==1.13.1`, `numpy==1.26.4`, TSB-AD 1.5) and
re-ran IForest (seed 0) and PCA on the **same 26 files** with the same
wrappers and HPs (`scripts/sklearn_snapshot_eval.py`).

| Detector | MAE, sklearn 1.9.1 | MAE, sklearn 1.3.2 |
|----------|--------------------|--------------------|
| IForest | 0.278565 | 0.278565 |
| PCA | 0.184726 | 0.184560 |

IForest MAE is identical to working precision (difference < 1e-16). That is
what we mean by **byte for byte**: the **VUS-PR table** is the same, not that
IsolationForest decision-score vectors were compared bitwise. PCA MAE moves
by less than 0.0002. **sklearn version is excluded.**

### 4.4 Remaining candidates, each excluded or not

Full table: `results/sklearn_snapshot/exclusion_checklist.csv`.

**1. Dataset version — not excluded.** We hashed the 26 Eval files
(`results/sklearn_snapshot/eval_file_sha256.csv`). Authors do not publish
per-file checksums for `TSB-AD-M.zip`. The multivariate dump was updated
after the paper. LOF matching the published column makes large file
corruption unlikely; it does not prove our bytes equal the 2024 dump.

**2. Origin of the published table — excluded as “we used the wrong CSV”.**
Our reference is GitHub
`benchmark_exp/benchmark_eval_results/multi_mergedTable_VUS-PR.csv` (current
`main`). On these 26 files the IForest / LOF / PCA columns match that CSV
with max absolute difference 0. The paper’s PDF reports 180-file *means*,
not this per-file table. What remains open is whether that CSV was produced
by TSB-AD 1.5 or by an earlier detector source.

**3. Hyperparameters — excluded.** `MULTI_HP` copies
`Optimal_Multi_algo_HP_dict`: IForest `n_estimators=25`, `max_features=0.8`;
LOF `n_neighbors=50`, `metric=euclidean`; PCA `n_components=0.25`. Wrapper
defaults would be IForest `n_estimators=100`, `max_features=1.0` and LOF
`n_neighbors=30`, `metric=minkowski`. LOF would not recover MAE 0.013 under
those defaults. Asserted in
`tests/test_tsb_protocol.py::test_multi_hp_matches_tsb_ad_optimal_multi`.

**4. Remaining dependencies.**

- sklearn 1.3.2 vs 1.9.1: **excluded** (§4.3).
- numpy / scipy as the cause of the 0.18 PCA gap: **excluded**. The 1.3.2
  snapshot used numpy 1.26.4 / scipy 1.13.1; the main env uses numpy 1.26.4 /
  scipy 1.17.1. PCA MAE moved by 0.00017.
- pyod: **excluded** as a runtime import. `IForest.py` / `PCA.py` comments
  say “adapted from pyod”; the fitted estimators are
  `sklearn.ensemble.IsolationForest` and `sklearn.decomposition.PCA`.

**5. Number of runs and seed — excluded** as an explanation of MAE 0.28.
IForest vs published, seeds `{0, 42, 123}`: MAE 0.279 / 0.261 / 0.266. The
mean of those three per-file means is still MAE 0.268.

**6. Detector source: multivariate `Window.convert` — not excluded; leading
candidate.** TSB-AD 1.5 always window-converts IForest and PCA, including
when `n_features > 1` (commit `684d383`, 2025-01-17). Commit `be4f095`
(2024-07-19) windowed only when `n_features == 1`. We replayed that 2024
rule on TSB-AD 1.5 by making `Window.convert` the identity on multivariate
input (`scripts/replay_2024_windowing.py`). Same files, same
`Optimal_Multi` HPs, same `find_length_rank` metric window.

| Detector | MAE, TSB-AD 1.5 (always window) | MAE, 2024-style (multivariate skip) | Spearman after replay |
|----------|---------------------------------|-------------------------------------|------------------------|
| PCA | 0.185 | **0.0049** | **0.990** |
| IForest (seed 0) | 0.279 | 0.073 | 0.917 |

PCA is recovered at LOF quality (13 of 26 files match to 1e-6; largest
residual 0.031 on SMAP 144). IForest MAE falls from 0.279 to 0.073 and is
**not closed**. Largest remaining files: `008_MSL` abs 0.394, `017_MSL`
0.335, `118_TAO` 0.172. Later commits (`a79f315` “update norm”, `9179dee`
“Fix multivariate normalization”) were not isolated. IsolationForest
stochasticity on the unwindowed 55-dimensional matrix is also still in
play.

**Summary.** sklearn version, wrapper-default HPs, pyod, seed averaging, and
“wrong GitHub CSV” are excluded. Dataset bytes vs the authors’ 2024 dump
are not excluded (no author hashes). The 2024 vs 1.5 multivariate windowing
change is the candidate that actually moves the numbers. PCA under that
replay matches the published column; IForest does not fully. That is a
concrete question for the TSB-AD authors (`docs/tsb_ad_question.md`),
phrased as “how was the table produced?”, not “you have a bug”. This
checkout has no GitHub login; the issue is not filed from here.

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

IForest and PCA under TSB-AD 1.5 do not recover the published columns
(§4.1, §4.4). Any comparison of MTAD-GAT with IForest, LOF, and PCA is
therefore a comparison of **our runs** on the same 26 files under the same
protocol, not a comparison with the published TSB-AD numbers. IForest is the
per-file mean over seeds `{0, 42, 123}`; MTAD-GAT likewise; LOF and PCA are
single runs.

Per-source means of those our-run scores:

| Source | IForest | LOF | PCA | MTAD-GAT |
|--------|---------|-----|-----|----------|
| MSL | 0.454 | 0.144 | 0.309 | 0.357 |
| SMAP | 0.332 | 0.056 | 0.199 | 0.189 |
| TAO | 0.612 | 0.709 | 0.732 | 0.999 |

Per-series winner (highest our-run VUS-PR): MTAD-GAT 11, IForest 9, PCA 6,
LOF 0. All four TAO series go to MTAD-GAT. MSL is mixed (IForest 6,
MTAD-GAT 5, PCA 3). SMAP is mixed (IForest 3, PCA 3, MTAD-GAT 2). Table:
`results/our_runs_per_series.csv`.

Two-sided Wilcoxon signed-rank test on the 26 paired per-series means
(`results/our_runs_wilcoxon.csv`):

| Pair | median(a−b) | p | a wins | b wins |
|------|-------------|---|--------|--------|
| MTAD-GAT vs IForest | −0.087 | 0.58 | 12 | 14 |
| MTAD-GAT vs LOF | +0.114 | 6.2×10⁻⁶ | 24 | 2 |
| MTAD-GAT vs PCA | +0.047 | 0.35 | 17 | 9 |

**In our setup** the MTAD-GAT vs IForest and MTAD-GAT vs PCA differences are
not significant. The MTAD-GAT vs LOF difference is. That is not a claim that
“MTAD-GAT is better” or “worse”: 26 files, one hyperparameter set, 20
epochs, Tuning on six laptop-sized series. The useful fact is the
heterogeneity (TAO vs SMAP), not a ranking.

### 5.3 TELCO / C-MTAD-GAT

Not run. Copied Macro affiliation F1 from Malacarne et al., Table VI:
DC-VAE 0.663, MTAD-GAT 0.430, β-MTAD-GAT 0.647, C-MTAD-GAT 0.690. Copied
Macro pointwise F1, Table VIII: DC-VAE 0.134, MTAD-GAT 0.052, β-MTAD-GAT
0.120, C-MTAD-GAT 0.160. Our column is empty (`ours_available=False`).

## 6. Limitations

1. **Sample.** Twenty-six series, three sources (MSL, SMAP, TAO), no
   SWaT/PSM/SMD-heavy tail. Subset means are not 180-file leaderboard means.
2. **Seeds.** Three IForest seeds is the minimum useful set. Mean-of-std
   hides SMAP 148/150.
3. **MTAD-GAT in our setup.** Compact log: 26 files, one HP set (window 64,
   GRU 64), 20 epochs, Tuning on six laptop-sized series, not Zhao et al.
   and not C-MTAD-GAT. Training-loss is not a metric. Do not conclude that
   the method is better or worse than IForest / LOF / PCA. The Wilcoxon
   tests in §5.2 are paired our-run scores on this slice.
4. **TELCO missing.** Closed behind DataPort login and a paid subscription
   ($40/month as of 2026-11). We do not pay. Future work; loader only.
5. **COOPER unused.** No official anomaly labels. Synthetic-label insertion
   would be a different experiment; v0.1 does not run it.
6. **IForest/PCA vs the 2024 table.** sklearn 1.3.2 is excluded. The 2024
   multivariate windowing rule recovers PCA (MAE 0.005) and does not fully
   recover IForest (MAE 0.073). Dataset bytes vs the authors’ dump are not
   excluded. Checklist: §4.4.
7. **DOI.** Tag `v0.1.0` is ready to deposit. This tree does not contain a
   Zenodo DOI. No GitHub remote is configured on the machine that tagged it.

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

Python 3.10–3.12, `OMP_NUM_THREADS=1`. Code is MIT (`LICENSE`). Dataset
licences and the TELCO access note are in `docs/licenses.md`. Cite Liu &
Paparrizos (TSB-AD, https://github.com/thedatumorg/TSB-AD), Zhao et al.
(MTAD-GAT), Malacarne et al. (C-MTAD-GAT), and García González et al.
(TELCO) — not this wrapper. See `CITATION.cff`. Dates and frozen numbers:
`docs/achievements.md`.

## 8. What v0.2 should add

Do not wait for TSB-AD authors or for TELCO access to call v0.1 done. v0.2,
in order of value:

1. File `docs/tsb_ad_question.md` as a GitHub issue or discussion once `gh`
   is logged in. If the authors confirm the 2024 windowing source, treat
   TSB-AD 1.5 IForest/PCA as a different detector from the published table.
2. Isolate the remaining IForest MAE 0.073 (normalization commits
   `a79f315` / `9179dee`, or IsolationForest on the unwindowed matrix).
3. TELCO remains future work unless licensed access is obtained. If it is,
   keep a loader only.
4. A larger neural budget (closer to Zhao et al. / the full Tuning list),
   still labelled “our runs”, still without ranking the compact 20-epoch
   log as a method result.
5. Extend the Eval subset toward the full `TSB-AD-M-Eva.csv` list.

## References

1. S. Malacarne et al., “Scalable Context-Aware Graph Attention for
   Unsupervised Anomaly Detection in Large-Scale Mobile Networks,”
   arXiv:2605.00482, 2026.
2. Q. Liu and J. Paparrizos, “The Elephant in the Room: Towards A Reliable
   Time-Series Anomaly Detection Benchmark,” NeurIPS, 2024. Code:
   https://github.com/thedatumorg/TSB-AD. Package TSB-AD 1.5. Commit
   `be4f095` (2024-07-19); multivariate windowing `684d383` (2025-01-17).
3. H. Zhao et al., “Multivariate Time-Series Anomaly Detection via Graph
   Attention Network,” ICDM, 2020.
4. G. García González et al., “One Model to Find Them All,” IEEE TNSM, 2023.
   Dataset: TELCO, IEEE DataPort DOI 10.21227/skpg-0539.
5. J. Paparrizos et al., volume-under-surface metrics for range-based time
   series anomaly detection (VUS-PR / VUS-ROC).
