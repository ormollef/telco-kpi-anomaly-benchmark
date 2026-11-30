#!/usr/bin/env bash
# One-command v0.1 run: TSB-AD-M Eval subset (official protocol, several seeds).
# TELCO is not downloaded (DataPort login / closed access; not paid; future work).
# Compact MTAD-GAT on 26 Eval files is scripts/mtad_gat_eval.py, not this script.
set -euo pipefail
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export VECLIB_MAXIMUM_THREADS="${VECLIB_MAXIMUM_THREADS:-1}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [[ -x "$ROOT/.conda/bin/python" ]]; then
  PYTHON="$ROOT/.conda/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
else
  echo "Python 3.10–3.12 is required." >&2
  exit 1
fi

echo "Using $($PYTHON -c 'import sys; print(sys.executable, sys.version.split()[0])')"
"$PYTHON" -m pip install -e "$ROOT" -q
"$PYTHON" -m pip install -r "$ROOT/requirements.txt" -q
"$PYTHON" -m pytest "$ROOT/tests" -q
"$PYTHON" -m telco_ad.cli reproduce
echo "Done. Tables are in results/. TELCO status is in results/telco_status.json"
echo "A Zenodo DOI is intentionally not minted at v0.1; mint it after the Eval numbers look right."
