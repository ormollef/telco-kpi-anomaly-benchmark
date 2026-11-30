#!/usr/bin/env python3
"""Re-run IForest and PCA on the 26-file Eval subset under a pinned sklearn.

TSB-AD commit be4f095 (2024-07-19, pre-NeurIPS) pins scikit_learn==1.3.2.
Later commits loosened this to scikit-learn>=1.3.2. This script is meant to
run in a *separate* interpreter so it does not share sklearn 1.9 with the
project env.

Usage (from repo root, after creating the snapshot venv):

  .venv-sklearn132/bin/python scripts/sklearn_snapshot_eval.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import numpy as np
import pandas as pd
import sklearn


def main() -> int:
    from telco_ad.eval.tsb_protocol import (
        compare_to_published,
        load_eval_filenames,
        run_official_eval,
    )
    from telco_ad.paths import RAW_DIR, RESULTS_DIR

    out_dir = RESULTS_DIR / "sklearn_snapshot"
    out_dir.mkdir(parents=True, exist_ok=True)
    names = load_eval_filenames()
    files = [RAW_DIR / "tsb-ad-m" / n for n in names if (RAW_DIR / "tsb-ad-m" / n).exists()]
    if len(files) < 20:
        print(f"Need 20+ Eval CSVs, found {len(files)}", file=sys.stderr)
        return 1

    print(f"python {sys.version.split()[0]}")
    print(f"sklearn {sklearn.__version__}")
    print(f"n_files {len(files)}")

    raw = run_official_eval(
        files,
        detectors=("IForest", "PCA"),
        seeds=(0,),
        sliding_window=None,
    )
    per_file, summary = compare_to_published(raw, iforest_seed=0)
    raw.to_csv(out_dir / "eval.csv", index=False)
    per_file.to_csv(out_dir / "vs_published.csv", index=False)
    summary.to_csv(out_dir / "vs_published_summary.csv", index=False)
    meta = {
        "python": sys.version.split()[0],
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "n_files": len(files),
        "source_pin": (
            "TSB-AD commit be4f095 (2024-07-19) requirements.txt: scikit_learn==1.3.2. "
            "Later loosened to scikit-learn>=1.3.2."
        ),
    }
    (out_dir / "env.json").write_text(json.dumps(meta, indent=2))
    print(summary.to_string(index=False))
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
