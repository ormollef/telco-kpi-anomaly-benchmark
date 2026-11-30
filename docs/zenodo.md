# Zenodo deposit for v0.1.0

This checkout has no GitHub remote and no Zenodo token, so a DOI cannot be
minted from here. The git tag `v0.1.0` is the snapshot.

1. Create a public Git repository (GitHub, GitLab, or similar) and push
   `master` plus tag `v0.1.0`.
2. Either enable the GitHub–Zenodo webhook and make a GitHub Release from
   that tag, or upload a zip of the tagged tree at
   https://zenodo.org/ (login, New upload, communities optional).
3. Do **not** include `data/raw/`. The deposit is code, configs, result
   tables, and `docs/`. Dataset licences: `docs/licenses.md`.
4. Once Zenodo returns a DOI, put it in `CITATION.cff` (`doi:` on the
   software record) and in the README, then tag `v0.1.1` if you need a
   DOI-bearing tree.

Do not wait for TSB-AD authors or TELCO access. v0.2 can add those later.
