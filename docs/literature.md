# Literature notes

This repository is a reproduction benchmark, not a new method. The papers below
shaped the design. Official C-MTAD-GAT code was not found on the paper page,
GitHub, or Hugging Face (checked 2026-11-29).

## Core papers from the assignment

1. **Malacarne et al., arXiv 2605.00482 (May 2026), also arXiv 2604.27172.**
   C-MTAD-GAT: one shared graph-attention model across many mobile-network
   elements. Architecture: context-conditioned conv, feature/temporal GATv2,
   GRU, deterministic reconstruction head + multi-step forecast, exponential
   quantile thresholds on validation residuals. Public numbers are on TELCO
   (DC-VAE release). No official code at the time of this repo.

2. **Islam & Miranskyy, arXiv 2602.13288 (Feb 2026).**
   Careful comparison of GRU, TCN, Transformer, TSMixer on heterogeneous cloud
   telemetry. Used here as a template for “fixed splits, fixed seeds, report
   what did not match”.

3. **DAST, arXiv 2606.06261 (June 2026).**
   O-RAN KPIs rendered as images and checked with VLM/LLM. Directional reading
   only; not reproduced.

4. **Fault Detection in Mobile Networks Using Diffusion Models, arXiv 2404.09240 (2024).**
   Diffusion models for multivariate telecom KPI series. Out of default scope.

5. **Liu & Paparrizos, NeurIPS 2024: TSB-AD.**
   1070 series, 40 datasets. Primary metric: **VUS-PR**. Package:
   `pip install TSB-AD`. This is the evaluation backbone.

6. **PaAno, arXiv 2602.01359.**
   Patch method on TSB-AD with VUS-PR as the headline metric.

7. **Yeh, arXiv 2604.02445.**
   Reproducible Matrix Profile on TSB-AD. Repository layout (one-command run,
   pinned seed, honest limitations) is the style this repo follows.

## Extra (time permitting)

- Multi-Scale ConvLSTM with transfer learning, arXiv 2410.03732, trained on a
  public dataset. Not implemented in v0.1.

## Datasets

| Name | Role | Access |
|------|------|--------|
| TELCO | Real mobile-ISP KPIs, 12 series, 5 min, 7 months, NOC labels | IEEE DataPort DOI 10.21227/skpg-0539 (login) |
| TSB-AD-U/M | Methodological AD benchmark | `thedatum.org` zips + GitHub samples |
| COOPER | Synthetic 5G PM indicators, 84 cells | Hugging Face `sincerelin/COOPER` |
| cellularX | Named in the assignment; dump not verified | local drop-in `data/raw/cellularx/` |
