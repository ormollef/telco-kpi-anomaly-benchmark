from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = ROOT / "results"
CONFIG_DIR = ROOT / "configs"
OUTPUTS_DIR = ROOT / "outputs"


def ensure_dirs() -> None:
    for path in (RAW_DIR, PROCESSED_DIR, RESULTS_DIR, OUTPUTS_DIR):
        path.mkdir(parents=True, exist_ok=True)
