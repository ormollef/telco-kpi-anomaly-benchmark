from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from telco_ad.paths import RAW_DIR
from telco_ad.schema import SeriesBundle


def _parse_tsb_name(path: Path) -> tuple[str, int]:
    """Parse TSB-AD filename: ..._tr_<train_end>_1st_<first_anomaly>.csv"""
    m = re.search(r"_tr_(\d+)_1st_(\d+)", path.stem)
    train_end = int(m.group(1)) if m else 0
    return path.stem, train_end


def load_tsb_file(path: Path) -> SeriesBundle:
    df = pd.read_csv(path).dropna()
    if "Label" not in df.columns:
        raise ValueError(f"{path} has no Label column")
    values = df.drop(columns=["Label"]).to_numpy(dtype=float)
    labels = df["Label"].to_numpy(dtype=int)
    name, train_end = _parse_tsb_name(path)
    if train_end <= 0 or train_end >= len(df):
        train_end = max(1, int(0.4 * len(df)))
    return SeriesBundle(
        name=name,
        values=values,
        labels=labels if labels.ndim == 1 else labels,
        train_end=train_end,
        feature_names=[c for c in df.columns if c != "Label"],
        source="TSB-AD",
        notes=str(path),
    )


def load_tsb_dir(kind: str = "u", limit: int | None = None) -> list[SeriesBundle]:
    folder = RAW_DIR / f"tsb-ad-{kind.lower()}"
    files = sorted(folder.rglob("*.csv"))
    if limit is not None:
        files = files[:limit]
    bundles = []
    for path in files:
        try:
            bundles.append(load_tsb_file(path))
        except Exception:
            continue
    return bundles


def load_tsb_named(kind: str, names: list[str]) -> list[SeriesBundle]:
    folder = RAW_DIR / f"tsb-ad-{kind.lower()}"
    bundles = []
    for name in names:
        path = folder / name
        if not path.exists():
            matches = list(folder.rglob(name))
            path = matches[0] if matches else path
        if not path.exists():
            continue
        try:
            bundles.append(load_tsb_file(path))
        except Exception:
            continue
    return bundles


def _read_telco_table(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    # First column is timestamp; remaining columns are TS1..TS12 (names vary).
    time_col = df.columns[0]
    df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
    df = df.sort_values(time_col).reset_index(drop=True)
    return df


def load_telco() -> SeriesBundle | None:
    root = RAW_DIR / "telco"
    if not root.exists():
        return None
    csvs = list(root.rglob("*.csv"))
    if not csvs:
        return None

    def _pick(patterns: list[str]) -> Path | None:
        lowered = {p.name.lower(): p for p in csvs}
        for pat in patterns:
            for name, path in lowered.items():
                if pat in name:
                    return path
        return None

    data_train = _pick(["data_train", "train_data", "x_train"])
    data_val = _pick(["data_val", "val_data", "data_valid", "x_val"])
    data_test = _pick(["data_test", "test_data", "x_test"])
    lab_train = _pick(["labels_train", "label_train", "y_train"])
    lab_val = _pick(["labels_val", "label_val", "y_val", "labels_valid"])
    lab_test = _pick(["labels_test", "label_test", "y_test"])

    if data_train is None or data_test is None:
        # Single concatenated file fallback.
        data_all = _pick(["data", "telco"])
        lab_all = _pick(["label"])
        if data_all is None or lab_all is None:
            return None
        x = _read_telco_table(data_all)
        y = _read_telco_table(lab_all)
        values = x.iloc[:, 1:].to_numpy(dtype=float)
        labels = y.iloc[:, 1:].to_numpy(dtype=int)
        n = len(values)
        # Original split: Jan-Mar train, Apr val, May-Jul test ≈ 3/1/3 months.
        train_end = int(n * 4 / 7)
        return SeriesBundle(
            name="TELCO",
            values=values,
            labels=labels,
            train_end=train_end,
            feature_names=list(x.columns[1:]),
            timestamps=pd.DatetimeIndex(x.iloc[:, 0]),
            source="TELCO (IEEE DataPort 10.21227/skpg-0539)",
        )

    frames = [_read_telco_table(data_train)]
    labs = [_read_telco_table(lab_train)] if lab_train else [None]
    train_end = len(frames[0])
    if data_val is not None:
        frames.append(_read_telco_table(data_val))
        labs.append(_read_telco_table(lab_val) if lab_val else None)
        train_end = sum(len(f) for f in frames)
    frames.append(_read_telco_table(data_test))
    labs.append(_read_telco_table(lab_test) if lab_test else None)

    x = pd.concat(frames, ignore_index=True)
    values = x.iloc[:, 1:].to_numpy(dtype=float)
    if all(l is not None for l in labs):
        y = pd.concat(labs, ignore_index=True)
        labels = y.iloc[:, 1:].to_numpy(dtype=int)
    else:
        labels = np.zeros_like(values, dtype=int)
    return SeriesBundle(
        name="TELCO",
        values=values,
        labels=labels,
        train_end=train_end,
        feature_names=list(x.columns[1:]),
        timestamps=pd.DatetimeIndex(pd.to_datetime(x.iloc[:, 0], errors="coerce")),
        source="TELCO (IEEE DataPort 10.21227/skpg-0539)",
        notes="time-ordered train/val/test split from the original release",
    )


def load_cooper(max_cells: int = 1, inject_anomalies: bool = True, seed: int = 42) -> list[SeriesBundle]:
    """Load COOPER cells. The public dump has no AD labels; we optionally inject them."""
    root = RAW_DIR / "cooper"
    path = root / "cooper.parquet"
    extra = []
    if root.exists():
        extra = [p for p in list(root.rglob("*.parquet")) + list(root.rglob("*.csv")) if p.stat().st_size > 1024]
    csv_fallback = [p for p in extra if p.suffix.lower() == ".csv"]
    parquet_fallback = [p for p in extra if p.suffix.lower() == ".parquet"]
    if not path.exists() and parquet_fallback:
        path = parquet_fallback[0]
    if not path.exists() and not csv_fallback:
        return []
    df = None
    if path.exists():
        try:
            df = pd.read_parquet(path)
        except Exception:
            try:
                df = pd.read_csv(path)
            except Exception:
                df = None
    if df is None and csv_fallback:
        df = pd.read_csv(csv_fallback[0])
    if df is None:
        return []

    cell_col = next((c for c in df.columns if "cell" in c.lower()), None)
    time_col = next((c for c in df.columns if "time" in c.lower() or "date" in c.lower()), None)
    if cell_col is None:
        return []
    preferred = [c for c in df.columns if any(k in c.lower() for k in ("thp", "rrc", "ho", "unavail", "uecntx"))]
    numeric = [c for c in preferred if c in df.select_dtypes(include=[np.number]).columns]
    if len(numeric) < 6:
        numeric = df.select_dtypes(include=[np.number]).columns.tolist()[:8]
    else:
        numeric = numeric[:8]
    rng = np.random.default_rng(seed)
    bundles = []
    for cell, g in df.groupby(cell_col):
        if len(bundles) >= max_cells:
            break
        g = g.sort_values(time_col) if time_col in g.columns else g
        values = g[numeric].to_numpy(dtype=float)
        values = np.nan_to_num(values, nan=0.0)
        labels = np.zeros(len(values), dtype=int)
        notes = "COOPER synthetic 5G PM indicators; no official AD labels."
        if inject_anomalies and len(values) > 80:
            n_events = 3
            for _ in range(n_events):
                start = int(rng.integers(len(values) // 2, max(len(values) // 2 + 1, len(values) - 12)))
                width = int(rng.integers(3, 10))
                feat = int(rng.integers(0, values.shape[1]))
                labels[start : start + width] = 1
                values[start : start + width, feat] *= 1.0 + float(rng.uniform(2.0, 5.0))
            notes += " Injected spike events for a labelled smoke test (not real faults)."
        train_end = max(20, int(0.6 * len(values)))
        ts = pd.to_datetime(g[time_col], errors="coerce") if time_col else None
        bundles.append(
            SeriesBundle(
                name=f"COOPER_{cell}",
                values=values,
                labels=labels,
                train_end=train_end,
                feature_names=list(numeric),
                timestamps=pd.DatetimeIndex(ts) if ts is not None else None,
                source="COOPER (Hugging Face sincerelin/COOPER)",
                notes=notes,
            )
        )
    return bundles


def load_cellularx() -> list[SeriesBundle]:
    root = RAW_DIR / "cellularx"
    if not root.exists():
        return []
    bundles = []
    for path in sorted(root.rglob("*.csv")):
        df = pd.read_csv(path).dropna(how="all")
        label_col = next((c for c in df.columns if c.lower() in {"label", "anomaly", "is_anomaly"}), None)
        ts_col = next((c for c in df.columns if "time" in c.lower() or "date" in c.lower()), None)
        drop = [c for c in [label_col, ts_col] if c]
        values = df.drop(columns=drop, errors="ignore").select_dtypes(include=[np.number]).to_numpy(dtype=float)
        if values.size == 0:
            continue
        labels = df[label_col].to_numpy(dtype=int) if label_col else np.zeros(len(df), dtype=int)
        train_end = max(1, int(0.5 * len(df)))
        bundles.append(
            SeriesBundle(
                name=f"cellularx_{path.stem}",
                values=values,
                labels=labels,
                train_end=train_end,
                feature_names=list(df.drop(columns=drop, errors="ignore").select_dtypes(include=[np.number]).columns),
                source="cellularX (local files)",
            )
        )
    return bundles


def make_synthetic_telco(seed: int = 42) -> SeriesBundle:
    """Pipeline smoke-test series with TELCO-like shape. Not the real TELCO dataset."""
    rng = np.random.default_rng(seed)
    freq = "5min"
    # 40 days at 5 min keeps the cadence of TELCO without a 60k-point smoke test.
    idx = pd.date_range("2021-01-01", periods=12 * 24 * 40, freq=freq)
    n = len(idx)
    t = np.arange(n)
    feats = []
    labels = []
    for k in range(12):
        daily = np.sin(2 * np.pi * t / (12 * 24) + k)
        weekly = 0.4 * np.sin(2 * np.pi * t / (12 * 24 * 7) + k / 3)
        noise = 0.15 * rng.standard_normal(n)
        x = 1.2 + 0.5 * k + daily + weekly + noise
        y = np.zeros(n, dtype=int)
        for start in rng.choice(np.arange(n // 2, n - 48), size=4, replace=False):
            width = int(rng.integers(6, 36))
            x[start : start + width] += rng.choice([-1.0, 1.0]) * rng.uniform(2.5, 4.0)
            y[start : start + width] = 1
        feats.append(x)
        labels.append(y)
    values = np.stack(feats, axis=1)
    y = np.stack(labels, axis=1)
    train_end = int(0.6 * n)
    return SeriesBundle(
        name="synthetic_TELCO_shape",
        values=values,
        labels=y,
        train_end=train_end,
        feature_names=[f"TS{i+1}" for i in range(12)],
        timestamps=idx,
        source="synthetic (TELCO-shaped smoke test)",
        notes="NOT the IEEE DataPort TELCO dataset. Used only when real TELCO files are absent.",
    )


def load_available_datasets(
    n_tsb: int = 8,
    include_synthetic_telco: bool = True,
) -> dict[str, list[SeriesBundle]]:
    out: dict[str, list[SeriesBundle]] = {
        "tsb-ad-u": load_tsb_dir("u", limit=n_tsb),
        "tsb-ad-m": load_tsb_dir("m", limit=2),
        "telco": [],
        "cooper": load_cooper(),
        "cellularx": load_cellularx(),
        "synthetic": [],
    }
    telco = load_telco()
    if telco is not None:
        out["telco"] = [telco]
    elif include_synthetic_telco:
        out["synthetic"] = [make_synthetic_telco()]
    return out
