# telco-kpi-anomaly-benchmark

Honest reproduction of **anomaly detectors on open telco KPI data**. This
repository does not propose a new method. It packages a one-command benchmark
so that Isolation Forest, LOF, PCA and a compact **MTAD-GAT reimplementation**
can be compared with published C-MTAD-GAT numbers on the public TELCO set.

> Official C-MTAD-GAT code was not found (paper page, GitHub, Hugging Face,
> 2026-11-29). The neural model here is **our PyTorch reimplementation** of
> MTAD-GAT (Zhao et al., ICDM 2020), with GATv2 and a deterministic GRU
> autoencoder — the backbone C-MTAD-GAT extends. It is **not** the authors'
> system and does **not** use their TELCO hyperparameters (paper: window 577,
> horizon 257, GRU hidden 820, 150 epochs).

Primary evaluation metric: **VUS-PR** (Liu & Paparrizos, TSB-AD, NeurIPS 2024).

## Reproduce in one command

Python **3.10–3.12** (a local conda env is created at `.conda/` if you follow
the setup below).

```bash
conda create -p .conda python=3.11 -y
./reproduce.sh
```

Equivalent:

```bash
.conda/bin/python -m pip install -e . -r requirements.txt
.conda/bin/python -m telco_ad.cli reproduce --seed 42
```

Seed is **42** everywhere (`configs/default.yaml`).

### Numbers from this checkout

IForest on 8 TSB-AD-U series (`results/week1_iforest_tsb.csv`), TSB-AD `get_metrics`, seed 42:

| Series | VUS-PR | AUC-PR | Pointwise F1 |
|--------|--------|--------|----------------|
| NAB facility 001 | 0.198 | 0.165 | 0.255 |
| NAB webservice 003 | 0.189 | 0.196 | 0.185 |
| NAB facility 004 | 0.614 | 0.606 | 0.528 |
| NAB traffic 007 | 0.760 | 0.703 | 0.527 |
| NAB facility 011 | 0.601 | 0.578 | 0.518 |
| NAB synthetic 012 | 0.121 | 0.105 | 0.012 |
| NAB webservice 021 | 0.166 | 0.111 | 0.072 |
| MSL sensor 142 | 0.816 | 0.759 | 0.361 |

Compact MTAD-GAT (window 32, GRU 64, 8 epochs) on TSB-AD-M `057_SMD`: **VUS-PR 0.234**, pointwise F1 0.270. Training loss fell from 0.47 to 0.18. This is **not** a TELCO number.

Paper TELCO cells could not be filled: IEEE DataPort login is required. Copied C-MTAD-GAT Macro affiliation F1 is **0.690** vs MTAD-GAT **0.430** (Table VI).

### What the command does

1. Downloads a TSB-AD-U sample, tries COOPER, records the TELCO access path.
2. Runs Isolation Forest on several TSB-AD series and writes VUS-PR.
3. Runs IForest, LOF and PCA (first results table).
4. Trains compact MTAD-GAT on the best available multivariate set.
5. Writes `results/*.csv` and a comparison against the paper’s TELCO tables.

## Data (open sources only)

| Dataset | What it is | How this repo gets it |
|---------|------------|------------------------|
| **TELCO** | 12 KPIs, 5 min, Jan–Jul 2021, NOC labels, from a live mobile ISP | [IEEE DataPort](https://ieee-dataport.org/documents/telco), DOI [10.21227/skpg-0539](https://doi.org/10.21227/skpg-0539). Cited as reference [1] in Malacarne et al., §IV-A (the DC-VAE release). Login required; put CSVs in `data/raw/telco/` (see `data/README.md`). |
| **TSB-AD** | 1070 series / 40 datasets | `pip install TSB-AD`; sample CSVs from the GitHub tree; full zips at thedatum.org |
| **COOPER** | Synthetic 5G PM indicators (84 cells) | Hugging Face `sincerelin/COOPER` |
| **cellularX** | Named as a fallback in the assignment | No public dump verified. Drop files in `data/raw/cellularx/` |

Until TELCO files are present, neural/baseline tables are computed on TSB-AD,
COOPER, and a **synthetic TELCO-shaped smoke test** that is labelled
`synthetic_TELCO_shape` and is **not** the real dataset.

## Metrics

TSB-AD argues that point-adjusted F1 is biased and recommends **VUS-PR**:
PR-AUC integrated over a buffer around anomaly boundaries. When the `TSB-AD`
package imports successfully we call `TSB_AD.evaluation.metrics.get_metrics`.
Otherwise we report `VUS-PR-approx` (buffer-averaged PR-AUC) and say so in the
`metrics_backend` column.

For TELCO-style comparison we also report:

- timestamp-level precision / recall / F1
- event-level affiliation F1 as described by Malacarne et al. (overlap ⇒ TP)
- Macro / Micro / Union aggregations
- label-free exponential-quantile thresholds on validation residuals (no
  tuning on test labels)

Affiliation F1 on TELCO is known to be generous: a detector that flags every
timestamp still scores around 0.67 per feature. Read it together with
pointwise F1 and VUS-PR.

## Methods

| Method | Status |
|--------|--------|
| Isolation Forest (windowed) | sklearn; TSB-AD wrapper if installed |
| LOF | sklearn |
| PCA reconstruction | sklearn |
| MTAD-GAT | **Our reimplementation** (PyTorch) |
| C-MTAD-GAT | Paper numbers only unless you provide TELCO + accept the hyperparameter gap |

Thresholds are **unsupervised** (exponential quantile of validation scores,
`p=0.99`), matching the paper’s calibration protocol in spirit.

## Comparison with the paper

Copied from Malacarne et al., arXiv 2605.00482, Tables VI and VIII
(affiliation / pointwise F1 on TELCO, unsupervised thresholds):

**Affiliation F1 (Macro)**

| Model | P | R | F1 |
|-------|---|---|----|
| DC-VAE | 0.644 | 0.682 | 0.663 |
| MTAD-GAT | 0.589 | 0.339 | 0.430 |
| β-MTAD-GAT | 0.716 | 0.591 | 0.647 |
| C-MTAD-GAT | 0.707 | 0.673 | **0.690** |

**Pointwise F1 (Macro)**

| Model | P | R | F1 |
|-------|---|---|----|
| Random | 0.010 | 0.010 | 0.010 |
| DC-VAE | 0.220 | 0.096 | 0.134 |
| MTAD-GAT | 0.350 | 0.028 | 0.052 |
| β-MTAD-GAT | 0.385 | 0.071 | 0.120 |
| C-MTAD-GAT | 0.319 | 0.107 | **0.160** |

If our numbers on real TELCO diverge, likely reasons are: compact window/GRU,
fewer epochs, no Optuna search, GATv2+GRU-AE vs the original VAE-headed
MTAD-GAT, and possible differences in event-affiliation details. That gap is
the point of an honest first reproduction, not a claim that the paper is wrong.

## Project layout

```
configs/default.yaml          seed, windows, compact MTAD-GAT hparams
src/telco_ad/                 package
  cli.py                      telco-ad reproduce | week1 | baselines | neural
  data/                       TELCO / TSB-AD / COOPER loaders
  models/mtad_gat.py          reimplementation (cited, not copied as a dump)
  eval/                       VUS-PR, affiliation, unsupervised threshold
results/                      tables (CSV + Markdown)
docs/literature.md            reading notes for the assigned papers
reproduce.sh                  one command
```

## Citation

If you use this benchmark, cite the original works, not this wrapper:

```bibtex
@article{malacarne2026cmtadgat,
  title={Scalable Context-Aware Graph Attention for Unsupervised Anomaly Detection in Large-Scale Mobile Networks},
  author={Malacarne, Sara and Hoel-H{\o}iseth, Eirik and Aune, Erlend and Bir{\'o}, David Zsolt and Ruocco, Massimiliano},
  journal={arXiv preprint arXiv:2605.00482},
  year={2026}
}
@inproceedings{liu2024elephant,
  title={The Elephant in the Room: Towards A Reliable Time-Series Anomaly Detection Benchmark},
  author={Liu, Qinghua and Paparrizos, John},
  booktitle={NeurIPS},
  year={2024}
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

The MTAD-GAT architecture was cross-checked against the public reference
implementation [ML4ITS/mtad-gat-pytorch](https://github.com/ML4ITS/mtad-gat-pytorch)
(itself “inspired by” Zhao et al., not a bit-exact replica).
