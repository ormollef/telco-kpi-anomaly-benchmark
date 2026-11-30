# Before a public v0.1.1 release

Do not mint a DOI from tag `v0.1.0`: that snapshot still says the IForest
gap was unclosed. Do not move `v0.1.0`. Deposit **`v0.1.1`**.

This checkout has no GitHub remote and no Zenodo token.

1. **Commit author.** Existing commits use a local hostname email.
   Before the first public push, set GitHub noreply for *new* commits
   (`git config` locally if you want). Rewriting `a68a30a` / `163a68e`
   rewrites published history once a remote exists — do not do that after
   push. If you must fix author before the first push, use `git filter-repo`
   yourself; this checklist does not rewrite history.
2. **Public repository.** Create a public GitHub repo, push `master` and
   tags `v0.1.0` (historical) and `v0.1.1` (DOI).
3. **Zenodo.** Log in with GitHub, enable this repository, then create a
   GitHub Release from **`v0.1.1`**. The DOI is minted automatically.
4. **DOI in files.** After Zenodo returns a DOI, add it to `README.md` and
   `CITATION.cff` in a **new** commit. Leave tags where they are.
5. **Privacy.** Confirm no work paths or CSVs under `data/raw/`. Result
   tables must not contain absolute home paths.
6. **Author name.** In `CITATION.cff` use the same English spelling as
   GitHub and ORCID, plus ORCID if you have one.
7. **TSB-AD question.** Open `docs/tsb_ad_question.md` as a discussion or
   issue **after** the repo URL exists. Do not wait for a reply; that is v0.2.
