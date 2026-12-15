# Lightning talk (≈7 min) — table provenance, not a bug

**Title (EN).** The table that was not regenerated: TSB-AD-M IForest and
commit `f2bf6b3`

**Title (RU).** Таблица, которую не пересчитывали: TSB-AD-M, Isolation
Forest и коммит `f2bf6b3`

**Speaker.** Aleksei Zhizhkov ·
https://github.com/ormollef/telco-kpi-anomaly-benchmark
DOI: https://doi.org/10.5281/zenodo.24918581

**Take-away.** A public VUS-PR CSV can document an older detector than the
pip package. We helped document that provenance. TSB-AD maintainers
confirmed it ([issue #97](https://github.com/thedatumorg/TSB-AD/issues/97)).
This is not a claim that the benchmark is wrong.

**Do not say.** We found a bug. MTAD-GAT is better/worse than PCA. TELCO
was reproduced. sklearn caused the gap.

## Abstract (EN, ~140 words)

We reproduced the official TSB-AD-M protocol for Isolation Forest, LOF and
PCA. Under PyPI TSB-AD==1.5 LOF matches the GitHub
VUS-PR CSV; IForest and PCA do not. The CSV was uploaded at commit
`35ba9c3` and was not regenerated. Maintainers confirmed that those
columns are the `f2bf6b3` detectors: no multivariate `Window.convert`,
IForest/LOF `zscore` on axis 1, PCA `StandardScaler` without `zscore`.
PyPI TSB-AD==1.5 later always windows IForest/PCA and adds `zscore` to PCA;
`main` then changes zscore to axis 0, so even LOF diverges there. Our LOF
match is for PyPI TSB-AD==1.5, not `main`. Replaying the `f2bf6b3` IForest on
173 of 180 Eval files matches the CSV to 10⁻¹⁶. This is a reproduction
note about table provenance, not a new method and not a telco result.

## Аннотация (RU, ~140 слов)

Мы воспроизвели официальный протокол TSB-AD-M для Isolation Forest, LOF и
PCA. В PyPI TSB-AD==1.5 LOF совпадает с GitHub-таблицей VUS-PR, а
IForest и PCA — нет. CSV загрузили в коммите `35ba9c3` и больше не
пересчитывали. Мейнтейнеры подтвердили: колонки — это детекторы
`f2bf6b3` (без multivariate `Window.convert`, zscore по оси 1 у
IForest/LOF, у PCA — `StandardScaler` без zscore). В PyPI TSB-AD==1.5
IForest/PCA всегда оконные, к PCA добавили zscore; на `main` zscore сменили
на axis=0, поэтому там расходится уже и LOF. Наше совпадение LOF относится
к PyPI TSB-AD==1.5, не к `main`. Replay IForest `f2bf6b3` на 173 из 180 Eval
рядов совпадает с CSV до 10⁻¹⁶. Это заметка о происхождении таблицы, не
новый метод и не телеком-результат.

## 7-minute plan

| Min | Slide | Say |
|-----|--------|-----|
| 0:00–0:45 | What we ran | Honest reproduction, 26 then 173 files, VUS-PR, not a new detector. TELCO not used. |
| 0:45–1:45 | The gap | LOF matches on PyPI TSB-AD==1.5. IForest/PCA do not. Protocol is fine — otherwise LOF would fail too. |
| 1:45–3:15 | `git diff` | `sub=False` then always `Window.convert`. Hypothesis, not an accusation. |
| 3:15–4:45 | Replay | f2bf6b3 IForest on 173 files, MAE 10⁻¹⁶. PCA leftover is StandardScaler vs later zscore. |
| 4:45–6:15 | Maintainers | Issue #97: CSV was not regenerated. We helped document provenance. Package 1.5 ≠ `main` for LOF. |
| 6:15–7:00 | Take-away | Cite the CSV as `f2bf6b3`, 1.5 IForest as a different detector. Stop. |

Slides from v0.1.1: `docs/talks/lightning_v011_slides.md` (update slide 5
to “maintainers confirmed” before the talk). Screenshot of the reply:
`docs/screenshots/tsb_ad_issue97_comment.png`.
