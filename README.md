# telco-kpi-anomaly-benchmark

Telecom data are not used yet. This repository reproduces a general
benchmark (TSB-AD-M), not a telco result. TELCO is behind a paid DataPort
login; COOPER has no official anomaly labels. An open labelled
mobile-network KPI set is the next data task.

Honest **reproduction** of anomaly detectors on open data. This repository
does not propose a new method.

v0.1.1 answered two questions on **26 of 180** TSB-AD-M Eval series
(MSL / SMAP / TAO):

1. Do Isolation Forest, LOF and PCA, run with the **official TSB-AD
   multivariate protocol**, match the current GitHub VUS-PR CSV?
2. Where they do not under **PyPI TSB-AD==1.5**, which candidate causes can
   be ruled out, and which reconstruction is consistent with that CSV?

LOF matches the CSV (MAE 0.013, Spearman 0.986). A fixed VUS buffer of 100
was a protocol bug on TAO. sklearn 1.3.2 vs 1.9.1 leaves the IForest table
identical to within floating-point tolerance on the PyPI TSB-AD==1.5 path.
Replaying the pre-`684d383` detectors (no multivariate `Window.convert`;
IForest `zscore` on axis 1; scikit-learn 1.9.1, numpy 1.26.4) matches
the GitHub CSV on these 26 files (PCA MAE 0.005; IForest MAE 1.35×10⁻¹⁶).
TSB-AD maintainers **confirmed** that provenance
([#97](https://github.com/thedatumorg/TSB-AD/issues/97)): the CSV columns
are `f2bf6b3`, not a regenerated PyPI TSB-AD==1.5 table.
Compact MTAD-GAT: mean 0.404, **median 0.214**. Comparisons use PyPI
TSB-AD==1.5 IForest (**our runs**), not the GitHub table and not the ≤2024
replay. On `057_SMD` under PyPI TSB-AD==1.5, IForest and LOF match the
maintainers; PCA VUS-PR is **0.5141** vs their **0.3923**. Cause not
asserted.

The headline claim of the repo — reproducing C-MTAD-GAT on **TELCO** — is
**not** confirmed. IEEE DataPort requires login; dblp records `access:
closed`; we do not pay for a DataPort subscription. TELCO is future work.
See [TELCO access](#telco-access-future-work-not-paid).

Joint write-up with the EON1-Cell-U log: `docs/technical_report.md`
(doi:[10.5281/zenodo.25277664](https://doi.org/10.5281/zenodo.25277664)).

Version **v0.2.0**. Concept DOI:
[10.5281/zenodo.24918580](https://doi.org/10.5281/zenodo.24918580)
(v0.1.1 version DOI:
[10.5281/zenodo.24918581](https://doi.org/10.5281/zenodo.24918581)).
The v0.2.0 version DOI is minted by Zenodo from this GitHub Release and
will be recorded in a follow-up commit.
Repository: https://github.com/ormollef/telco-kpi-anomaly-benchmark

> Official C-MTAD-GAT code was not found (paper page, GitHub, Hugging Face,
> 2026-11-29). The neural model here is **our PyTorch reimplementation** of
> MTAD-GAT (Zhao et al., ICDM 2020), with GATv2 and a compact training budget.
> It is **not** the authors’ system and does **not** use their TELCO
> hyperparameters (paper: window 577, horizon 257, GRU hidden 820, 150 epochs).
> Compact-budget VUS-PR is a training log, not a method ranking.

Primary metric: **VUS-PR** (Liu & Paparrizos, TSB-AD, NeurIPS 2024).

## Reproduce in one command

Python **3.10–3.12**. A local conda env at `.conda/` is enough:

```bash
conda create -p .conda python=3.11 -y
./reproduce.sh
```

Equivalent:

```bash
.conda/bin/python -m pip install -e . -r requirements.txt
.conda/bin/python -m telco_ad.cli reproduce
```

This downloads (or extracts) the TSB-AD-M Eval subset, runs IForest / LOF /
PCA under the official protocol with seeds `{0, 42, 123}`, and writes
`results/`. IForest seed **0** is the TSB-AD class default and is the number
compared to the published table. The two-series MTAD-GAT smoke in `reproduce`
is a training log, not a ranking.

### What the command does *not* do

- It does not download TELCO (DataPort login / closed access / not paid).
- It does not claim that MTAD-GAT is better or worse than IForest / LOF / PCA.
- It does not rank compact MTAD-GAT against IForest / LOF / PCA. The 26-file
  log is `telco-ad neural-tune` then `telco-ad neural --eval-all`.
- It does not evaluate the full ~180-file TSB-AD-M Eval list.

## TSB-AD-M protocol (sanity check)

The IForest, PCA and LOF columns in `multi_mergedTable_VUS-PR.csv` are the
`f2bf6b3` detectors (TSB-AD
[#97](https://github.com/thedatumorg/TSB-AD/issues/97)); they are not
PyPI TSB-AD==1.5 and not current `main`. Our runs use **PyPI TSB-AD==1.5**.
LOF matches the CSV on PyPI TSB-AD==1.5; it would not on `main` after
`9179dee`.

To match that CSV we follow TSB-AD `main.py` and
`Optimal_Multi_algo_HP_dict` on the **1.5** package, then replay `f2bf6b3`
when the PyPI TSB-AD==1.5 path diverges:

| Detector | Hyperparameters | Series scored |
|----------|-----------------|---------------|
| IForest | `n_estimators=25`, `max_features=0.8`, `slidingWindow=100`, `random_state` in `{0,42,123}` | **full** series |
| LOF | `n_neighbors=50`, `metric=euclidean`, `slidingWindow=1` | **full** series |
| PCA | `n_components=0.25`, `slidingWindow=100` | **full** series |

Scores are min-max scaled to `[0, 1]`. Metrics come from
`TSB_AD.evaluation.metrics.get_metrics` with
`slidingWindow = find_length_rank(channel 0)` — the rule in
`benchmark_exp/Run_Detector_M.py`, not a global window of 100.

The 26 series are the MSL, SMAP and TAO files listed in
`configs/tsb_ad_m_eval_subset.txt` (from `TSB-AD-M-Eva.csv`). The remaining
154 Eval series were not scored, including several files above 100 MB
(CreditCard, SWaT, PSM) that were impractical on our hardware.

Compare subset means to the **same 26 files** in the published table, not to
the 180-file leaderboard averages (PCA 0.31 / IForest 0.20 / LOF 0.14).

### Numbers from this checkout

Official protocol, 26 Eval series, Python 3.11 / sklearn 1.9.1 / PyPI
TSB-AD==1.5. IForest compared at seed 0 (class default). Full table:
`results/tsb_ad_m_vs_published_summary.csv`.

| Detector | Mean VUS-PR (ours) | Mean VUS-PR (published, same 26 files) | MAE | Spearman | Protocol check |
|----------|--------------------|----------------------------------------|-----|----------|----------------|
| LOF | 0.204 | 0.200 | **0.013** | 0.986 | pass |
| IForest | 0.450 | 0.280 | 0.279 | 0.394 | fail under PyPI TSB-AD==1.5 |
| PCA | 0.340 | 0.259 | 0.185 | 0.647 | fail under PyPI TSB-AD==1.5 |

LOF matches the current GitHub CSV, so splits, full-series scoring and the
VUS-PR window are the TSB-AD ones. IForest/PCA HPs were read from the
constructed instances (`applied_hparams.json`), not inferred from LOF.
sklearn 1.3.2 vs 1.9.1 leaves IForest MAE identical to within floating-point
tolerance on the PyPI TSB-AD==1.5 path — identity of the VUS-PR table, not of score
vectors. Replaying pre-`684d383` IForest (no window, `zscore` axis=1;
scikit-learn 1.9.1, numpy 1.26.4) is consistent with the GitHub IForest
column on these 26 files (MAE 1.35×10⁻¹⁶). Skip-window PCA: MAE 0.005.
Checklist: `docs/report.md` §4.4. Question: `docs/tsb_ad_question.md`.

IForest seed std across `{0,42,123}` is 0.033 on average (median 0.018, max
0.195 on SMAP 148). Do not treat a single seed, or the mean of those stds, as
the full picture.

Compact MTAD-GAT (HPs from Tuning: window 64, GRU 64; then 26 Eval files ×
seeds `{0,42,123}`, 20 epochs) is a **log, not a ranking**:

| | Mean | Median | Q25 | Q75 | Min | Max |
|--|------|--------|-----|-----|-----|-----|
| VUS-PR | 0.404 | **0.214** | 0.086 | 0.688 | 0.015 | 1.000 |

TAO saturates near 1.0 and pulls the mean; several SMAP/MSL series sit below
0.1. IForest in this comparison is **PyPI TSB-AD==1.5** (always window), not
the ≤2024 replay (that column is CSV-check only). **In our setup** (26 files,
one HP set, 20 epochs): MTAD-GAT vs IForest p=0.58 (Holm **0.71**); vs PCA
p=0.35 (Holm **0.71**); vs LOF p=6.2×10⁻⁶ (Holm **1.9×10⁻⁵**). Per-series
winners: MTAD-GAT 11, IForest 9, PCA 6, LOF 0. Those are **our runs**.
Train-loss is in the CSV only. Tables: `results/neural_eval.csv`,
`results/our_runs_per_series.csv`. Re-run: `telco-ad neural-tune` then
`telco-ad neural --eval-all`.

**v0.2.0** scored **173 of 180** Eval files under PyPI TSB-AD==1.5 IForest
and the same compact MTAD-GAT HPs (commit `5cd5aaa`). LOF vs the GitHub CSV:
MAE **0.0052**, Spearman **0.989**. The PyPI TSB-AD==1.5 IForest/PCA gap
remains (MAE 0.126 / 0.159). 173/180 is not uniform: CreditCard and PSM are
missing entirely; CATSv2 keeps 1 of 5. Compact MTAD-GAT mean 0.350,
**median 0.175**. The `f2bf6b3` replay on these 173 files: IForest MAE
**1.39×10⁻¹⁶**; skip-window PCA MAE 0.0041. TSB-AD#97 / PR #100: the GitHub
CSV is that older path, not PyPI TSB-AD==1.5.

Series **inside a source are not independent**. Wilcoxon on 173 rows
overstates that. Effect size sits next to p (Hodges–Lehmann of paired
differences). Compact MTAD-GAT vs PyPI TSB-AD==1.5:

| Pair | n | median(a−b) | Hodges–Lehmann | p Holm | wins (a–b) |
|------|---|-------------|----------------|--------|------------|
| MTAD-GAT vs IForest | 173 | +0.006 | +0.038 | 2.4×10⁻³ | 104–69 |
| MTAD-GAT vs LOF | 173 | +0.070 | +0.150 | 6.5×10⁻²¹ | 145–28 |
| MTAD-GAT vs PCA | 173 | −0.003 | −0.062 | 2.2×10⁻³ | 82–91 |

A Holm p of 10⁻³ with median shift 0.006 is a small stable offset, not a
method ranking. Source-level Friedman (15 family means): χ²=11.72,
p=8.4×10⁻³; Nemenyi CD=1.21 separates only LOF vs PCA and LOF vs MTAD-GAT.

Our-run VUS-PR by source (n series, mean, median):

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

Exathlon pulls the unweighted PCA mean. Per-source median is the more
stable summary. Full tables: `results/our_runs_v02_by_source.md`,
`results/our_runs_v02_wilcoxon.md`.

## TELCO access (future work; not paid)

| | |
|--|--|
| Page | https://ieee-dataport.org/documents/telco |
| DOI | [10.21227/skpg-0539](https://doi.org/10.21227/skpg-0539) |
| License on the page | Creative Commons Attribution |
| Download | **LOGIN TO ACCESS DATASET FILES** |
| dblp | `access: closed` |
| DataPort subscription | Individual plans are paid ($40/month as of 2026-11). A free IEEE account is not enough for every dataset. |

This repository does not pay for DataPort access. TELCO is **future work**.
The loader expects

```
data/raw/telco/data_{train,val,test}.csv
data/raw/telco/labels_{train,val,test}.csv
```

If you later have a licensed copy, drop the files there and re-run. DataPort
terms often forbid redistribution — do not commit the CSVs. Until then, paper
Tables VI / VIII are **copied**, not reproduced
(`results/comparison_with_paper.csv`). A synthetic TELCO-shaped series may be
built for loader tests; it is labelled `synthetic_TELCO_shape` and is not the
dataset.

## Data (open sources only)

| Dataset | What it is | How this repo gets it |
|---------|------------|------------------------|
| **TSB-AD-M Eval subset** | 26 multivariate series (MSL, SMAP, TAO) | `TSB-AD-M.zip` from thedatum.org; only listed CSVs are extracted |
| **TSB-AD-U sample** | Univariate smoke-test series | `TSB-AD-U.zip` |
| **TELCO** | 12 KPIs, 5 min, Jan–Jul 2021, NOC labels | IEEE DataPort — **not downloaded; future work** |
| **COOPER** | Synthetic 5G PM indicators (no AD labels) | Retrieved via `snapshot_download`; **not used for v0.1 evaluation** |
| **cellularX** | Named as a fallback in the assignment | No public dump verified |

Dataset licenses: `docs/licenses.md`. Nothing under `data/raw/` is committed.

## Methods

| Method | Status |
|--------|--------|
| Isolation Forest, LOF, PCA | Official TSB-AD wrappers + published multivariate HPs |
| MTAD-GAT | **Our reimplementation** (PyTorch). HPs from Tuning; Eval is 26 files × 3 seeds. Not ranked. |
| C-MTAD-GAT | Paper numbers only. No TELCO files, no official code. |

Thresholds for the optional TELCO-style test-split numbers are unsupervised
(exponential quantile of validation scores, `p=0.99`). The TSB-AD comparison
does not use those thresholds: VUS-PR is threshold-free.

## Project layout

```
configs/default.yaml                 seeds, compact MTAD-GAT hparams
configs/tsb_ad_m_eval_subset.txt     26 Eval filenames
configs/tsb_ad_m_tuning_subset.txt   laptop-sized Tuning filenames
src/telco_ad/
  cli.py                             telco-ad reproduce | eval-tsb | neural-tune | neural --eval-all
  eval/tsb_protocol.py               official TSB-AD-M protocol
  models/mtad_gat.py                 reimplementation (cited, not copied)
  data/                              TELCO / TSB-AD / COOPER loaders
results/reference/                   published VUS-PR table (IForest/LOF/PCA)
results/sklearn_snapshot/            IForest/PCA under sklearn 1.3.2
docs/report.md                       English technical report (v0.2.0)
docs/licenses.md                     dataset licences and TELCO access
docs/achievements.md                 dates, commits, frozen numbers
docs/tsb_ad_question.md              draft question for TSB-AD authors
docs/release_checklist.md            publish order (v0.2.0; do not move v0.1.1)
docs/zenodo.md                       concept DOI now; version DOI after Release
CITATION.cff
LICENSE                              MIT
environment.yml                      conda recipe
requirements.lock.txt                exact freeze at v0.1.1
reproduce.sh                         one command
scripts/sklearn_snapshot_eval.py     sklearn 1.3.2 IForest/PCA rerun
scripts/replay_2024_windowing.py     2024 multivariate Window.convert replay
scripts/summarize_v02.py             source tables, Holm, Friedman–Nemenyi
scripts/mtad_gat_eval.py             Tuning then 26 Eval × 3 seeds
```


## Citation

Cite the original works for methods and datasets. Cite this repository for
the reproduction pipeline. See `CITATION.cff`.

```bibtex
@software{zhizhkov2026telcoad,
  author = {Zhizhkov, Aleksei},
  title = {telco-kpi-anomaly-benchmark},
  year = {2026},
  version = {0.2.0},
  doi = {10.5281/zenodo.24918580},
  url = {https://github.com/ormollef/telco-kpi-anomaly-benchmark}
}
@inproceedings{liu2024elephant,
  title={The Elephant in the Room: Towards A Reliable Time-Series Anomaly Detection Benchmark},
  author={Liu, Qinghua and Paparrizos, John},
  booktitle={NeurIPS},
  year={2024}
}
@article{malacarne2026cmtadgat,
  title={Scalable Context-Aware Graph Attention for Unsupervised Anomaly Detection in Large-Scale Mobile Networks},
  author={Malacarne, Sara and Hoel-H{\o}iseth, Eirik and Aune, Erlend and Bir{\'o}, David Zsolt and Ruocco, Massimiliano},
  journal={arXiv preprint arXiv:2605.00482},
  year={2026}
}
@inproceedings{zhao2020mtadgat,
  title={Multivariate Time-Series Anomaly Detection via Graph Attention Network},
  author={Zhao, Hang and Wang, Yujing and Duan, Juanyong and Huang, Congrui and Cao, Defu and Tong, Yunhai and Xu, Bixiong and Bai, Jing and Tong, Jie and Zhang, Qi},
  booktitle={ICDM},
  year={2020}
}
@article{garciagonzalez2023dcvae,
  title={One Model to Find Them All: Deep Learning for Multivariate Time-Series Anomaly Detection in Mobile Network Data},
  author={Garc{\'i}a Gonz{\'a}lez, Gast{\'o}n and Martinez Tagliafico, Sergio and Fern{\'a}ndez, Alicia and G{\'o}mez, Gabriel and Acu{\~n}a, Jos{\'e} and Casas, Pedro},
  journal={IEEE TNSM},
  year={2023}
}
```

The MTAD-GAT architecture was cross-checked against
[ML4ITS/mtad-gat-pytorch](https://github.com/ML4ITS/mtad-gat-pytorch).
