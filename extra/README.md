# extra/ — post-freeze analyses (no frozen file is edited)

The live release (`live-forecast-2026-10`, `results/LIVE_MANIFEST.json`) freezes `src/`, `config/`, the data files and the forecast
files. Everything added after the freeze lives here or in new result files, and imports the frozen code unchanged.
`python extra/score_live_nov.py` re-checks all manifest hashes (63 of 64 match; `src/score.py` was edited later to add ROC AUC).

| Script | What it does | Output |
|---|---|---|
| `run_extra.py` | injects extra event windows (E2009, E2018, E2023, RECENT) into `folds.CFG` in memory and runs a frozen `src/` script | `results/forecasts/*_<event>_*.parquet` |
| `run_extra_tsfm.sh` | Chronos-2, TimesFM 2.5, Timestral, with and without ONI, on the extra windows | `results/extra_tsfm.log` |
| `oni_baselines.py` | ONI-phase climatology and ONI regression (same leakage rules) | `results/forecasts/oni_baselines_<event>.parquet` |
| `score_extra.py` | frozen `src/score.py` on all windows, separate folder | `results/scores_events/` |
| `pooled_extra.py` | frozen pooled block bootstrap over five El Nino windows incl. ONI baselines | `results/scores_extra_events/` |
| `overlap_test.py` | skill on rainfall shuffled across years (overlap-only level) | `results/scores_extra/overlap_test.csv` |
| `score_live_nov.py` | interim scoring of the frozen forecast for 2026-11 | `results/live_score_2026-11.csv`, `data/raw/weather_live_addendum/` |
| `score_live.py --month YYYY-MM` | same scoring for any target month (Nov 2026 to Jan 2027); `--check` compares with an existing score file | `results/live_score_<month>.csv`, `results/live_obs_<month>.csv` |
| `make_final_tables.py` | multi-event paper tables and `paper/extra_numbers.txt` | `paper/tab_skill_c.tex`, `paper/tab_oni_c.tex` |

Order: `run_extra.py src/baselines_ml.py --event E...` -> `run_extra_tsfm.sh` -> `oni_baselines.py --event E...` ->
`score_extra.py` -> `pooled_extra.py` -> `make_final_tables.py`.
