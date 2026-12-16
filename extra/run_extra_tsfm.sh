#!/bin/bash
# Foundation-model runs on the extra windows (frozen src/run_tsfm.py, unchanged settings). Logs to results/extra_tsfm.log
cd "$(dirname "$0")/.." || exit 1
for ev in E2009 E2018 E2023 RECENT; do
  for run in "" "--oni"; do
    echo "== chronos2 $ev $run $(date +%T)";  .venv-chronos/bin/python extra/run_extra.py src/run_tsfm.py --model chronos2 --event $ev $run
    echo "== timesfm $ev $run $(date +%T)";   .venv-timesfm/bin/python extra/run_extra.py src/run_tsfm.py --model timesfm --event $ev $run
    echo "== timestral $ev $run $(date +%T)"; .venv-timestral/bin/python extra/run_extra.py src/run_tsfm.py --model timestral --event $ev $run
  done
done
echo "TSFM EXTRA DONE $(date +%T)"
