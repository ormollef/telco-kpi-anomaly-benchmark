# Public release

Authorship is rewritten: **Aleksei Zhizhkov**
`<64593425+ormollef@users.noreply.github.com>`, ORCID
`https://orcid.org/0009-0009-3018-2486`. Local paths are stripped from git
history. Tag **`v0.1.0` is not in this checkout** and must not be created
or pushed. Do not move published tags.

## v0.2.0 (2026-12-15)

1. Commit the 173-file report, source tables, PyPI TSB-AD==1.5 wording, and
   the TSB-AD#97 follow-up text. Do **not** put a new Zenodo version DOI in
   this commit (`CITATION.cff` keeps the concept DOI 10.5281/zenodo.24918580).
2. Push `master`, then tag and push `v0.2.0` (do not move `v0.1.1`):

   ```bash
   git push origin master
   git tag -a v0.2.0 -m "v0.2.0: 173-file TSB-AD-M reproduction"
   git push origin v0.2.0
   ```

3. Create a GitHub Release from **`v0.2.0`**. Zenodo, already linked, mints
   a new version in the same concept record.
4. **Next commit:** put the new version DOI in `README.md` and
   `CITATION.cff`. Do not move the tag.

## v0.1.1 (done 2026-12-07)

Push **`master` and tag `v0.1.1` only**. Make the GitHub Release from that
tag. Do not `git push --mirror` (leftover local objects must stay local).

### 1. GitHub, then Zenodo, then Release

1. Create a **public** GitHub repository named `telco-kpi-anomaly-benchmark`
   under `ormollef`. No README/license from the GitHub wizard (they are
   already in this tree).
2. Push the branch and the tag:

   ```bash
   git remote add origin git@github.com:ormollef/telco-kpi-anomaly-benchmark.git
   git push -u origin master
   git push origin v0.1.1
   ```

3. Log in to Zenodo **with GitHub**. Zenodo → GitHub: enable **this**
   repository **before** creating a Release. If the Release comes first,
   no DOI is minted.
4. Create a GitHub Release from **`v0.1.1`**. Check the Zenodo record
   (author Aleksei Zhizhkov, MIT license, description).
5. **Next commit:** put the DOI in `README.md` and `CITATION.cff`. Do not
   move the tag. Do not put a software DOI in `docs/report.md` until that
   commit exists.
6. Put the repo URL in `docs/tsb_ad_question.md` and open a TSB-AD
   discussion. Keep it a question. Support the wording in `docs/report.md`
   §4.4. Do not add anything that was not checked. Do not wait for a
   reply (v0.2).

### 2. After the DOI exists

Fill `docs/achievements.md`: publication date, repo URL, DOI, discussion
URL. Not scored: 154 of 180 Eval series (full 180 not run); TELCO closed.
