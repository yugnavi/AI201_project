# Live forecast protocol

1. Data through 2026-10 (`live.data_through`); run `check_data.py` → READY.
2. Fit/forecast all essential models; save `results/live_forecast_2026-10.csv` (region, target month, model, quantiles, P(SPI <= -1)).
3. Record SHA-256 of the forecast file, data files and git commit in `results/LIVE_MANIFEST.json`.
4. Publish the frozen release (GitHub release now; Zenodo DOI when possible) BEFORE outcomes are known.
5. Score later as ERA5 months arrive; never modify the frozen file.

Note: the project is currently not a git repo — `git init` before step 3 so a commit hash exists.
