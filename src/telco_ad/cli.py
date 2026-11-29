from __future__ import annotations

import argparse
import json
import sys

from telco_ad.data import download_all
from telco_ad.pipeline import load_config, reproduce, run_baselines, run_neural, run_week1
from telco_ad.paths import RESULTS_DIR, ensure_dirs
from telco_ad.seed import set_seed


def _cfg(args) -> dict:
    cfg = load_config()
    if getattr(args, "seed", None) is not None:
        cfg["seed"] = args.seed
    if getattr(args, "epochs", None) is not None:
        cfg["mtad_gat"]["epochs"] = args.epochs
    return cfg


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="telco-ad",
        description="Reproduce open-data telco KPI anomaly-detection baselines.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--seed", type=int, default=None, help="RNG seed (default: 42 from config)")
    parser.add_argument("--seed", type=int, default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dl = sub.add_parser("download", parents=[common], help="Fetch open datasets into data/raw/")
    p_dl.add_argument("--zips", action="store_true", help="Also download full TSB-AD zip archives")

    sub.add_parser("week1", parents=[common], help="IForest + VUS-PR on several TSB-AD series")
    sub.add_parser("baselines", parents=[common], help="IForest / LOF / PCA table")
    p_nn = sub.add_parser("neural", parents=[common], help="Train compact MTAD-GAT reimplementation")
    p_nn.add_argument("--epochs", type=int, default=None)
    p_all = sub.add_parser("reproduce", parents=[common], help="Download + all weekly stages (one command)")
    p_all.add_argument("--epochs", type=int, default=None)

    args = parser.parse_args(argv)
    ensure_dirs()
    cfg = _cfg(args)
    set_seed(int(cfg["seed"]))

    if args.cmd == "download":
        report = download_all(include_zips=args.zips)
        print(json.dumps(report, indent=2))
        return 0
    if args.cmd == "week1":
        df = run_week1(cfg)
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(RESULTS_DIR / "week1_iforest_tsb.csv", index=False)
        print(df.to_string(index=False))
        return 0
    if args.cmd == "baselines":
        df = run_baselines(cfg)
        df.to_csv(RESULTS_DIR / "baselines.csv", index=False)
        print(df.to_string(index=False))
        return 0
    if args.cmd == "neural":
        df = run_neural(cfg)
        df.to_csv(RESULTS_DIR / "neural.csv", index=False)
        print(df.to_string(index=False))
        return 0
    if args.cmd == "reproduce":
        paths = reproduce(cfg)
        print("Wrote:")
        for k, p in paths.items():
            print(f"  {k}: {p}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
