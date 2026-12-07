# Lightning talk (5–10 min)

**Title.** When the GitHub CSV and TSB-AD 1.5 disagree: tracing IForest
with `git diff`

**One-sentence pitch.** We reproduced the official TSB-AD-M protocol on 26
of 180 Eval series and found that LOF matches the published VUS-PR CSV,
but Isolation Forest and PCA do not — until we replay the pre-`684d383`
windowing rule.

**Speaker.** Aleksei Zhizhkov · https://github.com/ormollef/telco-kpi-anomaly-benchmark
DOI: https://doi.org/10.5281/zenodo.24918581

**Audience.** Local ML / time-series meetup or an online reproducibility
session. Not a methods talk.

**Take-away.** A benchmark table can be consistent with an *older* detector
than the one in today’s pip package. Say “consistent with”, not “the
authors are wrong”. 26 of 180 is enough to ask the question; it is not
the 180-file mean.

**Do not say.** Compact MTAD-GAT is better/worse than IForest. TELCO was
reproduced. sklearn version caused the IForest gap.

## Where to send this

Draft only — submit from your own account:

1. A local ML / data meetup (5–10 min lightning slot).
2. An online reproducibility or time-series community (same abstract).

## Abstract (paste)

On 26 of 180 TSB-AD-M Eval series (MSL, SMAP, TAO), Isolation Forest,
LOF and PCA were run with the official multivariate protocol in TSB-AD
1.5. LOF matches the current GitHub VUS-PR CSV (MAE 0.013). IForest and
PCA do not. `git diff` between commits `f2bf6b3` and `684d383` shows that
before January 2025 the multivariate IForest path skipped
`Window.convert` and z-scored on axis 1. Replaying that rule is
consistent with the GitHub IForest column on those 26 files (MAE
1.35×10⁻¹⁶). The remaining 154 series were not scored. This is a
reproduction note, not a new detector.

Slides: `docs/talks/lightning_v011_slides.md`
