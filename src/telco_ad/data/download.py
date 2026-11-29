from __future__ import annotations

import json
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from telco_ad.paths import RAW_DIR, ensure_dirs

TSB_GITHUB_U = "https://raw.githubusercontent.com/TheDatumOrg/TSB-AD/main/Datasets/TSB-AD-U"
TSB_GITHUB_M = "https://raw.githubusercontent.com/TheDatumOrg/TSB-AD/main/Datasets/TSB-AD-M"
TSB_U_ZIP = "https://www.thedatum.org/datasets/TSB-AD-U.zip"
TSB_M_ZIP = "https://www.thedatum.org/datasets/TSB-AD-M.zip"
TELCO_PAGE = "https://ieee-dataport.org/documents/telco"
TELCO_DOI = "10.21227/skpg-0539"
COOPER_PARQUET = (
    "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/data/train-00000-of-00001.parquet"
)

# Small, diverse TSB-AD-U files that are hosted in the GitHub tree (not only the zip).
DEFAULT_TSB_U_FILES = [
    "001_NAB_id_1_Facility_tr_1007_1st_2014.csv",
    "003_NAB_id_3_WebService_tr_1362_1st_1462.csv",
    "004_NAB_id_4_Facility_tr_1007_1st_1437.csv",
    "007_NAB_id_7_Traffic_tr_624_1st_2087.csv",
    "012_NAB_id_12_Synthetic_tr_1007_1st_2787.csv",
    "021_NAB_id_21_WebService_tr_500_1st_565.csv",
    "142_MSL_id_3_Sensor_tr_1525_1st_4575.csv",
    "535_SMAP_id_5_Sensor_tr_1113_1st_1890.csv",
]
DEFAULT_TSB_M_FILES = [
    "057_SMD_id_1_Facility_tr_4529_1st_4629.csv",
]


def _fetch(url: str, dest: Path, timeout: int = 60) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return True
    req = urllib.request.Request(url, headers={"User-Agent": "telco-kpi-anomaly-benchmark/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if not data or data.startswith(b"404") or data.startswith(b"Not Found"):
            return False
        dest.write_bytes(data)
        return dest.stat().st_size > 0
    except (urllib.error.URLError, TimeoutError, ValueError):
        return False


def _extract_from_zip(zip_path: Path, names: list[str], dest: Path) -> list[str]:
    if not zip_path.exists():
        return []
    extracted = []
    with zipfile.ZipFile(zip_path) as zf:
        members = {Path(m).name: m for m in zf.namelist() if m.endswith(".csv")}
        for name in names:
            if (dest / name).exists():
                extracted.append(name)
                continue
            member = members.get(name)
            if member is None:
                continue
            dest.mkdir(parents=True, exist_ok=True)
            dest.joinpath(name).write_bytes(zf.read(member))
            extracted.append(name)
    return extracted


def download_tsb_samples() -> dict:
    ensure_dirs()
    u_dir = RAW_DIR / "tsb-ad-u"
    m_dir = RAW_DIR / "tsb-ad-m"
    zip_u = RAW_DIR / "TSB-AD-U.zip"
    if not zip_u.exists():
        _fetch(TSB_U_ZIP, zip_u, timeout=300)
    from_zip = _extract_from_zip(zip_u, DEFAULT_TSB_U_FILES, u_dir)
    got_u, missing_u = list(from_zip), []
    for name in DEFAULT_TSB_U_FILES:
        if (u_dir / name).exists():
            if name not in got_u:
                got_u.append(name)
            continue
        ok = _fetch(f"{TSB_GITHUB_U}/{name}", u_dir / name)
        (got_u if ok else missing_u).append(name)
    got_m, missing_m = [], []
    for name in DEFAULT_TSB_M_FILES:
        ok = (m_dir / name).exists() or _fetch(f"{TSB_GITHUB_M}/{name}", m_dir / name)
        (got_m if ok else missing_m).append(name)
    return {
        "tsb_u_ok": got_u,
        "tsb_u_missing": missing_u,
        "tsb_m_ok": got_m,
        "tsb_m_missing": missing_m,
    }


def download_tsb_zip(kind: str = "U") -> bool:
    """Optional full TSB-AD dump. Large; not required for the default reproduce path."""
    ensure_dirs()
    url = TSB_U_ZIP if kind.upper() == "U" else TSB_M_ZIP
    dest_dir = RAW_DIR / f"tsb-ad-{kind.lower()}"
    zip_path = RAW_DIR / f"TSB-AD-{kind.upper()}.zip"
    if dest_dir.exists() and any(dest_dir.glob("*.csv")):
        return True
    if not _fetch(url, zip_path, timeout=300):
        return False
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest_dir)
    return True


def download_cooper() -> bool:
    ensure_dirs()
    dest = RAW_DIR / "cooper" / "cooper.parquet"
    if dest.exists():
        return True
    # Hugging Face dataset layout can vary; try a few names.
    candidates = [
        COOPER_PARQUET,
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/cooper.parquet",
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/COOPER.parquet",
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/measurements_by_cell.parquet",
    ]
    for url in candidates:
        if _fetch(url, dest, timeout=120):
            return True
        if dest.exists():
            dest.unlink()
    return dest.exists()


def telco_status() -> dict:
    """TELCO is hosted on IEEE DataPort and typically requires a free login."""
    ensure_dirs()
    local = RAW_DIR / "telco"
    has_local = local.exists() and (
        any(local.glob("*.csv")) or any(local.rglob("*train*.csv")) or any(local.rglob("*data*.csv"))
    )
    return {
        "available_locally": bool(has_local),
        "source": TELCO_PAGE,
        "doi": TELCO_DOI,
        "expected_layout": "data/raw/telco/{data,labels}_{train,val,test}.csv",
        "note": (
            "Malacarne et al. cite the public TELCO benchmark released with DC-VAE "
            "(García González et al.). Files are on IEEE DataPort (DOI 10.21227/skpg-0539). "
            "Place the CSVs under data/raw/telco/ after download."
        ),
    }


def download_all(include_zips: bool = False) -> dict:
    report = {
        "tsb_samples": download_tsb_samples(),
        "cooper": download_cooper(),
        "telco": telco_status(),
        "cellularx": {
            "available_locally": (RAW_DIR / "cellularx").exists()
            and any((RAW_DIR / "cellularx").rglob("*.csv")),
            "note": (
                "No public dataset matching the name 'cellularX' (real KPIs from ~1000 users) "
                "could be verified. Drop CSVs into data/raw/cellularx/ if you have it. "
                "Related public alternatives: CellPAD, TelecomTS (Hugging Face AliMaatouk/TelecomTS)."
            ),
        },
    }
    if include_zips:
        report["tsb_u_zip"] = download_tsb_zip("U")
        report["tsb_m_zip"] = download_tsb_zip("M")
    (RAW_DIR / "download_report.json").write_text(json.dumps(report, indent=2))
    return report
