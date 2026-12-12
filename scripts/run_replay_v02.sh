#!/bin/zsh
# Pre-684d383 replay on the 173-file v0.2 list (resume CSV). Wall power.
# Does not overwrite the 26-file snapshot tables.
set -euo pipefail
cd "$(dirname "$0")/.."

POWER="$(pmset -g ps 2>/dev/null | awk -F"'" '/drawing from/{print $2}')"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONUNBUFFERED=1
mkdir -p results
tmux has-session -t telco-v02-replay 2>/dev/null && tmux kill-session -t telco-v02-replay || true
if [[ "$POWER" == "Battery Power" ]]; then
  echo "Battery: E-cores (taskpolicy -b). Plug in MagSafe to restart on P-cores; CSV resume is kept."
  RUN='caffeinate -i taskpolicy -b nice -n 10 .conda/bin/python -u scripts/replay_2024_windowing.py --both --eval-list configs/tsb_ad_m_eval_v02.txt >> results/replay_2024_v02.log 2>&1; echo EXIT:$? $(date) >> results/replay_2024_v02.log'
else
  echo "AC power: default QoS (P-cores)."
  RUN='caffeinate -dims .conda/bin/python -u scripts/replay_2024_windowing.py --both --eval-list configs/tsb_ad_m_eval_v02.txt >> results/replay_2024_v02.log 2>&1; echo EXIT:$? $(date) >> results/replay_2024_v02.log'
fi
tmux new-session -d -s telco-v02-replay -c "$PWD" "$RUN"
sleep 2
echo "replay: tmux attach -t telco-v02-replay"
echo "log:    tail -f results/replay_2024_v02.log"
pgrep -lf 'replay_2024_windowing' || true
