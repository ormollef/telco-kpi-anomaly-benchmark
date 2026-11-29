#!/usr/bin/env bash
# One-command reproduction. Uses the project conda env if present.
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
"$PYTHON" -m telco_ad.cli reproduce --seed 42
echo "Done. Tables are in results/"
