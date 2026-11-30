# Data layout

Nothing under `data/raw/` is committed. `reproduce.sh` downloads what it can.

```
data/raw/
  TSB-AD-M.zip       full multivariate dump (not unpacked whole)
  tsb-ad-m/          extracted Eval-subset CSVs only
  tsb-ad-u/          univariate smoke-test CSVs
  telco/             Real TELCO — empty until you obtain DataPort files
  cooper/            optional
  cellularx/         optional local drop-in
```

## TELCO (not available in this environment)

Malacarne et al. (arXiv 2605.00482), §IV-A, use the public TELCO benchmark:

- García González et al., IEEE TNSM 2023
- https://ieee-dataport.org/documents/telco
- DOI: 10.21227/skpg-0539
- DataPort page license: Creative Commons Attribution
- Download control on the public page: **LOGIN TO ACCESS DATASET FILES**
- dblp: `access: closed`
- IEEE DataPort individual subscriptions are paid ($40/month as of 2026-11).
  A free IEEE account is not sufficient for every dataset.

This repository does not pay for DataPort access. TELCO is future work. If
you have a licensed copy, place files as:

```
data/raw/telco/data_train.csv
data/raw/telco/data_val.csv
data/raw/telco/data_test.csv
data/raw/telco/labels_train.csv
data/raw/telco/labels_val.csv
data/raw/telco/labels_test.csv
```

Each CSV has a timestamp in the first column and 12 KPI columns. Splits are
Jan–Mar / April / May–Jul 2021 at 5-minute cadence.

Until those files are present, do not claim a TELCO reproduction. A
`synthetic_TELCO_shape` series is a loader smoke test only.

## TSB-AD-M Eval subset

26 moderate MSL / SMAP / TAO files from `TSB-AD-M-Eva.csv`, listed in
`configs/tsb_ad_m_eval_subset.txt`. Full zip: https://www.thedatum.org/datasets/TSB-AD-M.zip
Paper: Liu & Paparrizos, NeurIPS 2024. Package: `pip install TSB-AD`.

## COOPER / cellularX

COOPER: Hugging Face `sincerelin/COOPER` (Apache-2.0). Direct parquet URLs
were empty; `huggingface_hub.snapshot_download` retrieves
`dataset/train_data.csv`. No official AD labels. cellularX: no public dump
verified.
