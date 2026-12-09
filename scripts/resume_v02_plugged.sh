#!/bin/zsh
# Resume the v0.2 173-file jobs on performance cores (charger plugged in).
#
# Does not change the TSB-AD protocol: IForest stays n_jobs=1 in
# src/telco_ad/eval/tsb_protocol.py. One OpenMP thread avoids sklearn
# oversubscription. Default QoS lets macOS use P-cores; no nice / background.
# Already-scored rows are skipped via the CSV resume files.
#
# Usage (from the repo root, MagSafe connected):
#   chmod +x scripts/resume_v02_plugged.sh
#   ./scripts/resume_v02_plugged.sh

set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(pmset -g ps 2>/dev/null | awk -F"'" '/drawing from/{print $2}')" == "Battery Power" ]]; then
  echo "Plug in MagSafe first. This script is for wall power only."
  exit 1
fi

echo "Stopping previous eval/neural workers (CSV resume is kept)..."
pkill -f 'telco_ad.cli eval-tsb' 2>/dev/null || true
pkill -f 'telco_ad.cli neural --eval-list' 2>/dev/null || true
sleep 2
tmux has-session -t telco-v02-eval 2>/dev/null && tmux kill-session -t telco-v02-eval || true
tmux has-session -t telco-v02-neural 2>/dev/null && tmux kill-session -t telco-v02-neural || true

export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONUNBUFFERED=1
mkdir -p results

tmux new-session -d -s telco-v02-eval -c "$PWD" \
  'caffeinate -dims .conda/bin/python -u -m telco_ad.cli eval-tsb --eval-list configs/tsb_ad_m_eval_v02.txt --out-stem tsb_ad_m_eval_v02 >> results/tsb_ad_m_eval_v02.log 2>&1; echo EXIT:$? $(date) >> results/tsb_ad_m_eval_v02.log'

tmux new-session -d -s telco-v02-neural -c "$PWD" \
  'caffeinate -dims .conda/bin/python -u -m telco_ad.cli neural --eval-list configs/tsb_ad_m_eval_v02.txt --out-stem neural_eval_v02 >> results/neural_eval_v02.log 2>&1; echo EXIT:$? $(date) >> results/neural_eval_v02.log'

sleep 3
echo "IForest/LOF/PCA:  tmux attach -t telco-v02-eval"
echo "MTAD-GAT:         tmux attach -t telco-v02-neural"
echo "Detach without killing: Ctrl-B then D"
pgrep -lf 'telco_ad.cli' || true
