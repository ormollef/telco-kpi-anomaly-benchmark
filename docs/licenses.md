# Dataset and third-party licenses

This repository is MIT-licensed (see `LICENSE`). Datasets are **not**
redistributed. Download them yourself and keep them under `data/raw/`.

| Asset | License / access | What we ship |
|-------|------------------|--------------|
| This code | MIT | Full source |
| TSB-AD package (`pip install TSB-AD`) | Apache-2.0 (package header) | Dependency only |
| TSB-AD-U / TSB-AD-M CSV dumps ([thedatum.org](https://www.thedatum.org/datasets/TSB-AD-U.zip)) | Follow the TSB-AD project terms (NeurIPS 2024 benchmark). The series originate from NAB, MSL, SMAP, SMD, TAO, and others — each with its own original license. | Filenames + published VUS-PR numbers copied from the public TSB-AD result tables. No raw series in git. |
| TELCO, IEEE DataPort DOI [10.21227/skpg-0539](https://doi.org/10.21227/skpg-0539) | DataPort page: Creative Commons Attribution. **Files require login.** dblp records `access: closed`. Paid DataPort subscription ($40/month as of 2026-11). This repo does **not** pay; TELCO is future work. If access is obtained later, redistribution is often forbidden — loader only. | Loader only. No files. |
| COOPER (Hugging Face `sincerelin/COOPER`) | Apache-2.0 on the dataset card. Retrieved with `huggingface_hub.snapshot_download`. No official AD labels. | Loader only |
| MTAD-GAT architecture | Zhao et al., ICDM 2020; cross-checked against [ML4ITS/mtad-gat-pytorch](https://github.com/ML4ITS/mtad-gat-pytorch) | Our reimplementation, not a dump of either codebase |
| Published C-MTAD-GAT TELCO numbers | Copied from Malacarne et al., arXiv 2605.00482, Tables VI and VIII, for comparison | Numbers only |

## TELCO access (checked 2026-11-30)

The public DataPort page lists the zips (`TELCOdata_zip` 4.64 MB, `TELCOlabels_zip`
169 KB) but the download control is **LOGIN TO ACCESS DATASET FILES**. We do
not pay for a DataPort subscription. TELCO is future work. If a subscription
is used later, keep a loader only and do not commit the CSVs. Do not claim a
TELCO reproduction until licensed files are present under `data/raw/telco/`.

## What not to commit

Do not add anything under `data/raw/` to git. Result tables may quote
**metrics** computed on those files, not the files themselves.
