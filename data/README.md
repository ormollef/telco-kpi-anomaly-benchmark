# Data layout

Nothing under `data/raw/` is committed. `reproduce.sh` downloads what it can.

```
data/raw/
  tsb-ad-u/          TSB-AD univariate CSVs (NeurIPS 2024)
  tsb-ad-m/          TSB-AD multivariate CSVs
  telco/             Real TELCO (IEEE DataPort DOI 10.21227/skpg-0539)
  cooper/            COOPER synthetic 5G PM indicators
  cellularx/         Optional local drop-in
```

## TELCO (required for a true paper comparison)

Malacarne et al. (arXiv 2605.00482), section IV-A, point to the public TELCO
benchmark released with DC-VAE:

- García González et al., IEEE TNSM 2023
- IEEE DataPort: https://ieee-dataport.org/documents/telco
- DOI: 10.21227/skpg-0539

The portal requires a free IEEE DataPort account. After download, place files
here using one of these layouts:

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

Until those files are present the pipeline trains on TSB-AD, COOPER, and a
**synthetic TELCO-shaped smoke test** that is explicitly labelled as such.

## TSB-AD

- Paper: Liu & Paparrizos, NeurIPS 2024
- Package: `pip install TSB-AD`
- Full dumps: https://www.thedatum.org/datasets/TSB-AD-U.zip and TSB-AD-M.zip
- Default path downloads a small GitHub-hosted subset so `reproduce.sh` stays light.

## COOPER

Synthetic mobile-network PM indicators (Hugging Face `sincerelin/COOPER`).
No official anomaly labels; the loader can inject spike events for a smoke test.

## cellularX

No public dump matching that name was verified. Drop CSVs into
`data/raw/cellularx/` if you have it. Related public cellular KPI sources:
CellPAD, TelecomTS (`AliMaatouk/TelecomTS`).
