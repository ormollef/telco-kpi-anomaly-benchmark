#!/usr/bin/env python3
"""Wilcoxon + Holm on a TSB-AD-M eval CSV (our runs). Does not overwrite v0.1.1 tables."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from telco_ad.eval.stats import pairwise_wilcoxon_holm, per_file_detector_means


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", type=Path, required=True, help="raw eval CSV with file, detector, VUS-PR")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--detectors",
        nargs="+",
        default=["IForest", "LOF", "PCA"],
        help="Pairwise family (default: the three classical detectors)",
    )
    p.add_argument("--min-files", type=int, default=0, help="Refuse if fewer complete files")
    args = p.parse_args()
    df = pd.read_csv(args.csv)
    wide = per_file_detector_means(df)
    missing = [d for d in args.detectors if d not in wide.columns]
    if missing:
        raise SystemExit(f"detectors not in CSV: {missing}")
    wide = wide[args.detectors].dropna(how="any")
    if args.min_files and len(wide) < args.min_files:
        raise SystemExit(f"{len(wide)} complete files; need {args.min_files}")
    family = "{" + ",".join(args.detectors) + "}"
    table = pairwise_wilcoxon_holm(wide, detectors=args.detectors, family_label=family)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.out, index=False)
    print(table.to_string(index=False))
    print(f"wrote {args.out}  n_files={len(wide)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
