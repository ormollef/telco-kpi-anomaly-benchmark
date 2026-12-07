# Slides — 5–10 min (speaker notes under each heading)

---

## 1. What we did

Honest **reproduction** of TSB-AD-M IForest / LOF / PCA. Not a new method.

- 26 of 180 Eval files (MSL, SMAP, TAO)
- Official protocol, VUS-PR, seeds `{0, 42, 123}`
- Repo: github.com/ormollef/telco-kpi-anomaly-benchmark · DOI 10.5281/zenodo.24918581

*Note: TELCO was not downloaded (DataPort login / closed). Skip it.*

---

## 2. LOF matches; IForest and PCA do not

| Detector | Ours (TSB-AD 1.5) | GitHub CSV | MAE |
|----------|-------------------|------------|-----|
| LOF | 0.204 | 0.200 | **0.013** |
| IForest, seed 0 | 0.450 | 0.280 | 0.279 |
| PCA | 0.340 | 0.259 | 0.185 |

*Note: protocol is the TSB-AD one — LOF would not match otherwise.*

---

## 3. Candidates we could check

Ruled out on these 26 files: sklearn 1.3.2 vs 1.9.1 (IForest table identical
to 1e-16 on the 1.5 path); three seeds; pyod (not imported).

Not claimed: the paper PDF table, the 2024 data dump, the remaining 154 files.

---

## 4. `git diff` (Jan 2025)

Before `684d383`, `run_IForest(..., sub=False)` — no multivariate
`Window.convert`. IForest at `f2bf6b3` used `zscore(X, axis=1, ddof=1)`.

Replay of that path, sklearn 1.9.1, numpy 1.26.4: IForest MAE **1.35×10⁻¹⁶**
on the 26 scored files. Skip-window PCA MAE 0.005.

**Wording:** *consistent with* the GitHub CSV. Other equivalent paths are
not ruled out.

---

## 5. What we are asking TSB-AD

Issue: https://github.com/thedatumorg/TSB-AD/issues/97

Were the multivariate IForest/PCA columns produced with the pre-`684d383`
detectors? Should a TSB-AD 1.5 user treat those two columns as tied to
that source?

*Note: question, not a bug report. Do not wait for a reply to call v0.1 done.*

---

## 6. Limits (say this out loud)

- 26 of 180. TAO series are not independent.
- Compact MTAD-GAT is our reimplementation, 20 epochs — a log, not a ranking.
- Full Eval and TELCO are v0.2.

---

## Backup if asked “why not all 180?”

CreditCard 148 MB, SWaT 108 MB, PSM 101 MB, plus CATSv2 files 51–92 MB.
v0.2 scores the rest (173 files) and lists those seven as excluded.
