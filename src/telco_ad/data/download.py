from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from telco_ad.paths import RAW_DIR, ensure_dirs

COOPER_HF_REPO = "sincerelin/COOPER"
COOPER_HF_GIT = "https://huggingface.co/datasets/sincerelin/COOPER"

TSB_GITHUB_U = "https://raw.githubusercontent.com/TheDatumOrg/TSB-AD/main/Datasets/TSB-AD-U"
TSB_GITHUB_M = "https://raw.githubusercontent.com/TheDatumOrg/TSB-AD/main/Datasets/TSB-AD-M"
TSB_U_ZIP = "https://www.thedatum.org/datasets/TSB-AD-U.zip"
TSB_M_ZIP = "https://www.thedatum.org/datasets/TSB-AD-M.zip"
TELCO_PAGE = "https://ieee-dataport.org/documents/telco"
TELCO_DOI = "10.21227/skpg-0539"
TELCO_DBLP = "https://dblp.org/rec/data/10/GonzalezTFGAC23"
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
        if dest.suffix.lower() != ".zip" or _zip_readable(dest):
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


def _zip_readable(zip_path: Path) -> bool:
    if not zip_path.exists() or zip_path.stat().st_size < 1024:
        return False
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.namelist()
        return True
    except zipfile.BadZipFile:
        return False


def _extract_from_zip(zip_path: Path, names: list[str], dest: Path) -> list[str]:
    if not _zip_readable(zip_path):
        return []
    extracted = []
    with zipfile.ZipFile(zip_path) as zf:
        members = {Path(m).name: m for m in zf.namelist() if m.endswith(".csv")}
        for name in names:
            if (dest / name).exists() and (dest / name).stat().st_size > 0:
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
    eval_m = download_tsb_m_eval_subset()
    return {
        "tsb_u_ok": got_u,
        "tsb_u_missing": missing_u,
        "tsb_m_ok": got_m,
        "tsb_m_missing": missing_m,
        "tsb_m_eval": eval_m,
    }


def download_tsb_m_named(names: list[str]) -> dict:
    """Extract listed CSVs from TSB-AD-M.zip. Does not unpack the full archive."""
    ensure_dirs()
    m_dir = RAW_DIR / "tsb-ad-m"
    zip_path = RAW_DIR / "TSB-AD-M.zip"
    already = [n for n in names if (m_dir / n).exists() and (m_dir / n).stat().st_size > 0]
    missing = [n for n in names if n not in already]
    if missing and not _zip_readable(zip_path):
        # Another process (e.g. curl) may be writing the zip; wait before fetching.
        deadline = time.time() + 900
        last = -1
        while time.time() < deadline and not _zip_readable(zip_path):
            size = zip_path.stat().st_size if zip_path.exists() else 0
            if size > 0 and size == last:
                break
            last = size
            time.sleep(5)
        if not _zip_readable(zip_path):
            _fetch(TSB_M_ZIP, zip_path, timeout=900)
    from_zip = _extract_from_zip(zip_path, missing, m_dir) if missing else []
    still = [n for n in names if not ((m_dir / n).exists() and (m_dir / n).stat().st_size > 0)]
    github_ok = []
    leftover = []
    for name in still:
        ok = _fetch(f"{TSB_GITHUB_M}/{name}", m_dir / name, timeout=120)
        (github_ok if ok else leftover).append(name)
    present = [n for n in names if (m_dir / n).exists() and (m_dir / n).stat().st_size > 0]
    return {
        "requested": names,
        "present": present,
        "from_zip": already + from_zip,
        "from_github": github_ok,
        "missing": leftover,
        "zip_ready": _zip_readable(zip_path),
    }


def download_tsb_m_eval_subset() -> dict:
    """Extract the Eval subset from TSB-AD-M.zip."""
    from telco_ad.eval.tsb_protocol import load_eval_filenames

    return download_tsb_m_named(load_eval_filenames())


def download_tsb_m_tuning_subset() -> dict:
    """Extract the laptop-sized Tuning subset from TSB-AD-M.zip."""
    from telco_ad.eval.tsb_protocol import load_tuning_filenames

    return download_tsb_m_named(load_tuning_filenames())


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


def _cooper_usable_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    out = []
    for pat in ("*.parquet", "*.csv"):
        for p in root.rglob(pat):
            if p.stat().st_size > 1024:
                out.append(p)
    return out


def _copy_largest_cooper(files: list[Path], dest_dir: Path) -> bool:
    if not files:
        return False
    parquets = [p for p in files if p.suffix.lower() == ".parquet"]
    csvs = [p for p in files if p.suffix.lower() == ".csv"]
    if parquets:
        best, dest = max(parquets, key=lambda p: p.stat().st_size), dest_dir / "cooper.parquet"
    else:
        best, dest = max(csvs, key=lambda p: p.stat().st_size), dest_dir / "cooper.csv"
    dest_dir.mkdir(parents=True, exist_ok=True)
    if best.resolve() != dest.resolve():
        dest.write_bytes(best.read_bytes())
    return dest.exists() and dest.stat().st_size > 1024


def _cooper_ready(dest_dir: Path) -> bool:
    for name in ("cooper.parquet", "cooper.csv"):
        p = dest_dir / name
        if p.exists() and p.stat().st_size > 1024:
            head = p.read_bytes()[:8]
            if name.endswith(".parquet") and head.startswith(b"LocalCel"):
                continue
            return True
    return any(p.stat().st_size > 1024 for p in dest_dir.rglob("dataset/*.csv"))


def download_cooper() -> bool:
    """Fetch COOPER via huggingface_hub / git clone; direct parquet URLs were empty."""
    import shutil
    import subprocess

    ensure_dirs()
    dest_dir = RAW_DIR / "cooper"
    dest_dir.mkdir(parents=True, exist_ok=True)
    if _cooper_ready(dest_dir):
        return True

    hf_dir = dest_dir / "hf"
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=COOPER_HF_REPO,
            repo_type="dataset",
            local_dir=str(hf_dir),
        )
    except Exception:
        pass
    if _copy_largest_cooper(_cooper_usable_files(hf_dir), dest_dir):
        return True

    clone = dest_dir / "repo"
    if not clone.exists():
        git = shutil.which("git")
        if git:
            try:
                subprocess.run(
                    [git, "clone", "--depth", "1", COOPER_HF_GIT, str(clone)],
                    check=False,
                    timeout=180,
                    capture_output=True,
                )
            except (subprocess.TimeoutExpired, OSError):
                pass
    if _copy_largest_cooper(_cooper_usable_files(clone), dest_dir):
        return True

    dest = dest_dir / "cooper.parquet"
    candidates = [
        COOPER_PARQUET,
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/cooper.parquet",
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/COOPER.parquet",
        "https://huggingface.co/datasets/sincerelin/COOPER/resolve/main/measurements_by_cell.parquet",
    ]
    for url in candidates:
        if _fetch(url, dest, timeout=120) and dest.stat().st_size > 1024:
            return True
        if dest.exists():
            dest.unlink()
    return _cooper_ready(dest_dir)


def telco_status() -> dict:
    """TELCO is on IEEE DataPort; files are not downloadable without a login."""
    ensure_dirs()
    local = RAW_DIR / "telco"
    has_local = local.exists() and (
        any(local.glob("*.csv")) or any(local.rglob("*train*.csv")) or any(local.rglob("*data*.csv"))
    )
    return {
        "available_locally": bool(has_local),
        "source": TELCO_PAGE,
        "doi": TELCO_DOI,
        "dblp": TELCO_DBLP,
        "dataport_license": "Creative Commons Attribution (as shown on the DataPort page)",
        "access": "closed",
        "expected_layout": "data/raw/telco/{data,labels}_{train,val,test}.csv",
        "note": (
            "TELCO (García González et al., IEEE DataPort DOI 10.21227/skpg-0539) is "
            "the dataset Malacarne et al. use in §IV-A. The public page lists the zips "
            "but the download control is LOGIN TO ACCESS DATASET FILES. dblp records "
            "access:closed. IEEE DataPort individual subscriptions are paid "
            "($40/month as of 2026-11); a free IEEE account is not sufficient for every "
            "dataset. This repository does not pay for access. TELCO is future work. "
            "If a subscription is used later, DataPort terms often forbid redistribution "
            "— keep a loader only, never commit the CSVs. Place files under "
            "data/raw/telco/ if you have licensed access. Do not claim a TELCO "
            "reproduction until then."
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
