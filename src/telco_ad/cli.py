from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from telco_ad.data import download_all, telco_status
from telco_ad.pipeline import (
    _write_md_table,
    load_config,
    reproduce,
    run_baselines,
    run_neural,
    run_neural_tune,
    run_tsb_eval,
    run_week1,
    write_neural_tables,
)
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

    sub.add_parser("week1", parents=[common], help="Smoke: IForest + VUS-PR on several TSB-AD-U series")
    sub.add_parser("baselines", parents=[common], help="Smoke: IForest / LOF / PCA (legacy per-feature table)")
    p_eval = sub.add_parser("eval-tsb", parents=[common], help="Official TSB-AD-M protocol on the Eval subset")
    p_eval.add_argument(
        "--eval-list",
        type=str,
        default=None,
        help="Filename list (default: configs/tsb_ad_m_eval_subset.txt). "
        "v0.2: configs/tsb_ad_m_eval_v02.txt",
    )
    p_eval.add_argument(
        "--out-stem",
        type=str,
        default=None,
        help="results/<stem>.csv prefix (default: tsb_ad_m_eval). "
        "Does not overwrite v0.1.1 tables when set.",
    )
    p_nn = sub.add_parser("neural", parents=[common], help="Train compact MTAD-GAT reimplementation (several seeds)")
    p_nn.add_argument("--epochs", type=int, default=None)
    p_nn.add_argument(
        "--eval-all",
        action="store_true",
        help="26 Eval files × config seeds. Hyperparameters must come from neural-tune, not Eval.",
    )
    p_nn.add_argument(
        "--eval-list",
        type=str,
        default=None,
        help="Eval filename list (v0.2: configs/tsb_ad_m_eval_v02.txt). Implies Eval split.",
    )
    p_nn.add_argument(
        "--out-stem",
        type=str,
        default=None,
        help="results/<stem>.csv (default: neural_eval if Eval, else neural). "
        "Does not overwrite v0.1.1 tables when set.",
    )
    sub.add_parser(
        "neural-tune",
        parents=[common],
        help="Grid-search compact MTAD-GAT on the TSB-AD-M Tuning subset (not Eval)",
    )
    p_all = sub.add_parser("reproduce", parents=[common], help="Eval subset + neural + TELCO status (one command)")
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
    if args.cmd == "eval-tsb":
        eval_list = Path(args.eval_list) if getattr(args, "eval_list", None) else None
        stem = getattr(args, "out_stem", None) or "tsb_ad_m_eval"
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        resume_csv = RESULTS_DIR / f"{stem}.csv"
        raw, seed_summary, per_file, vs_pub = run_tsb_eval(
            cfg, eval_list=eval_list, resume_csv=resume_csv
        )
        raw.to_csv(RESULTS_DIR / f"{stem}.csv", index=False)
        seed_summary.to_csv(RESULTS_DIR / f"{stem}_mean_std.csv", index=False)
        per_file.to_csv(RESULTS_DIR / f"{stem}_vs_published.csv", index=False)
        vs_pub.to_csv(RESULTS_DIR / f"{stem}_vs_published_summary.csv", index=False)
        _write_md_table(vs_pub, RESULTS_DIR / f"{stem}_vs_published_summary.md", "TSB-AD-M vs published VUS-PR")
        _write_md_table(seed_summary, RESULTS_DIR / f"{stem}_mean_std.md", "TSB-AD-M Eval — mean ± std")
        print(vs_pub.to_string(index=False))
        print()
        print(seed_summary.to_string(index=False))
        return 0
    if args.cmd == "neural-tune":
        df, best = run_neural_tune(cfg)
        print(df.to_string(index=False))
        print()
        print("Best Tuning median VUS-PR:", json.dumps(best))
        print("Apply these hyperparameters in configs/default.yaml before neural --eval-all.")
        return 0
    if args.cmd == "neural":
        eval_list = Path(args.eval_list) if getattr(args, "eval_list", None) else None
        eval_all = bool(getattr(args, "eval_all", False) or eval_list)
        stem = getattr(args, "out_stem", None)
        if not stem:
            stem = "neural_eval" if eval_all else "neural"
        out_csv = RESULTS_DIR / f"{stem}.csv"
        df = run_neural(cfg, eval_all=eval_all, eval_list=eval_list, out_csv=out_csv)
        df.to_csv(out_csv, index=False)
        write_neural_tables(df, stem=stem)
        print(df.to_string(index=False))
        print()
        print("Note: compact MTAD-GAT is not ranked against IForest/LOF/PCA.")
        print("Train-loss is in the CSV only; it is not a detection metric.")
        print(json.dumps(telco_status(), indent=2))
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
