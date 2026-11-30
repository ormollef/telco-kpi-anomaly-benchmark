#!/usr/bin/env python3
"""Tune compact MTAD-GAT on TSB-AD-M Tuning, then score the 26-file Eval split.

Hyperparameters are chosen on Tuning only. Eval is a held-out measurement.
Train-loss is written to CSV and is not a comparison metric.

Usage (from repo root, project interpreter):

  .conda/bin/python scripts/mtad_gat_eval.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def main() -> int:
    from telco_ad.paths import RESULTS_DIR, ensure_dirs
    from telco_ad.pipeline import load_config, run_neural, run_neural_tune, write_neural_tables

    ensure_dirs()
    cfg = load_config()
    print("Tuning on TSB-AD-M Tuning subset (not Eval)...")
    tune_df, best = run_neural_tune(cfg)
    print(tune_df.to_string(index=False))
    print("best", json.dumps(best))
    print("Eval: 26 files × seeds", cfg.get("seeds"))
    eval_df = run_neural(cfg, eval_all=True, resume=True)
    eval_df.to_csv(RESULTS_DIR / "neural_eval.csv", index=False)
    write_neural_tables(eval_df, stem="neural_eval")
    print(eval_df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
