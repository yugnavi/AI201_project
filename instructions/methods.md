# Methods checklist

Tick items as they are done and verified. Each item feeds the Methods section of the write-up. Leakage items (L) block everything after them.

## 1. Data
- [x] Download ERA5 daily precip + mean temp per region point (`download_weather.py`); `MANIFEST.json` written. 43/43 files; BARMM_p1 was supplied manually by a classmate from the same API (see `data/raw/weather/PROVENANCE.md`; full-series check against the API done 2026-11-30: identical, see PROVENANCE.md)
- [x] Download ONI (`download_oni.py`); season → centre month mapping documented (921 months, 1950-01 to 2026-09)
- [x] Download PSA palay by ecosystem/quarter/province (`download_psa.py`; 218 rows = 109 geolocations x 2 ecosystems, 1987-2026; SHA-256 2de2081f...; 2026 Q4 is `..` = not yet available; honest user agent used, API limit 10 req/10 s respected)
- [x] Aggregate PSA provinces to regions consistent with `config/regions.yaml` (`src/build_psa_regions.py` -> `data/processed/psa_region_quarterly.csv`, `psa_region_rainfed_share.csv`; sums of provinces match PSA region rows to 0.0% for 2005/2010/2015/2020; check in `results/psa_check.txt`). NCR has no palay rows -> exposure N/A. Not yet handled/verify: Sulu (listed under R09 and BARMM in different years), Cotabato City / Maguindanao splits
- [x] Document Negros Island Region handling: PSA lists NIR from 2024 Q1; its children are remapped (Negros Occidental + Bacolod City -> R06; Negros Oriental + Siquijor -> R07), NIR parent row ignored; weather points follow the same split (Bacolod in R06, Dumaguete in R07). R06 continuity checked across 2024
- [x] Note latest PSA year is preliminary (2026 has Q1-Q3 at most; 2026 Q4 = `..`; rainfed share uses full years 2021-2025 only)
- [ ] State ERA5 tropical/pre-1979 rainfall limitation; credit Copernicus
- [ ] Region point coordinates and number of points per region listed in a table

## 2. Monthly series and SPI
- [ ] Daily → monthly regional series (`build_monthly.py`) → `data/processed/region_monthly.csv`
- [ ] SPI self-test passes (`python src/spi.py`)
- [ ] (L) SPI reference = 30 years before each event window (`spi.reference_for`), never full series
- [ ] SPI-3 computed per region; distribution fit and handling of zero rainfall documented
- [ ] `check_data.py` run; `results/data_check.txt` read; GO decision recorded
- [ ] Most regions show SPI-3 <= -1 in 1997–98 and 2015–16 (sanity check)

## 3. Experimental design
- [ ] Events and NEUTRAL window defined in `config/experiment.yaml`
- [ ] Horizons 1–3 months; origin = every month in each window
- [x] (L) Inputs end at origin t; targets t+1..t+3 (assert in `folds.py`; tested on real data: 187 folds per event = 17 regions x 11 origins, perturbing post-origin rainfall leaves history unchanged)
- [x] (L) ONI used only up to t-1 at origin t (assert in `folds.py`; checked: origin 2015-10 -> last ONI month 2015-09)
- [ ] Univariate and +ONI runs defined for every model
- [ ] Quantiles 0.1–0.9; point forecast = median

## 4. Models
- [ ] Climatology baseline (fit on pre-window data)
- [ ] Persistence baseline
- [ ] LightGBM: features, lags, quantile objective documented
- [ ] (L) ML refitted per fold on pre-window data; no tuning on test windows
- [ ] Chronos-2: env `.venv-chronos` works (chronos-forecasting 2.3.2, torch 2.15.0, weights `amazon/chronos-2` cached, revision pinned 29ec3766... in config/experiment.yaml); smoke test passed via `src/tsfm_smoke_test.py`. Settings as run in the backtests (src/run_tsfm.py): context 240 months, quantiles 0.1-0.9, device cpu, ONI as past covariate with value at origin missing. NOTE: first 11-region E2015 outputs were seen before the code freeze (20:00 edits); checked 2026-11-30: current code reproduces them exactly (max diff 0.0 for Chronos-2, TimesFM, Timestral; 1.8e-15 for ML), so no E2015-relevant setting changed after seeing them (`results/RULE4_CHECK.md`)
- [ ] TimesFM 2.5: env `.venv-timesfm` works (timesfm 3.0.2, class `TimesFM_2p5_200M_torch`, torch 2.15.0, weights `google/timesfm-2.5-200m-pytorch` cached, revision pinned 29ec3766... in config/experiment.yaml); smoke test passed. Settings as run: context 240 (library rounds max_context up to a multiple of the patch length, i.e. 256; verified in source), flip-invariance, continuous quantile head, fix_quantile_crossing; +ONI = ONI(t-1) carried forward over the horizon via XReg (needs jax; documented design choice, not a native past covariate)
- [ ] Covariate (ONI) handling per TSFM described
- [ ] Random seeds and package versions recorded per env (versions above; `pip freeze` per env still to save to results/)
- [ ] Note: the smoke test printed observed SPI-3 next to ONE forecast (R06, origin 2015-10, E2015). Nothing was tuned on it, but do not choose settings by looking at it; freeze them from priors/config before the real E2015 run
- [x] Optional: Timestral-209M (zero-shot, `.venv-timestral`, weights `mistralai/Timestral-209M` snapshot 9874d252ab0aae16f7f7c999f98f98d6ad7d8365, revision now pinned in config; pin verified to give identical E2015 output) and random forest: E2015 and NEUTRAL rerun on 17 regions 2026-11-30; Timestral is part of the live forecast (added to `live_forecast.py` TSFM_PY 2026-11-30, before the freeze)

## 5. Scoring
- [ ] MAE on median forecast
- [ ] CRPS from quantiles (method stated)
- [ ] Drought detection at SPI <= -1: hit rate, false alarm rate
- [ ] Peirce/Hanssen-Kuipers skill (if time)
- [ ] Skill relative to climatology by horizon × event × model, univariate vs +ONI
- [x] Bootstrap CIs for skill and Peirce: `src/bootstrap_ci.py`, circular block bootstrap over ORIGIN months (block 3, 5000 reps, regions kept together, model and climatology paired); block-1 sensitivity run; ~11 origins per event so intervals are wide; not a test of generalisation to other events
- [ ] Per-region results reported
- [ ] Honest reporting when climatology wins

## 6. Live forecast
- [ ] Data through 2026-10; `check_data.py` says READY
- [ ] All essential models run; `results/live_forecast_2026-10.csv` saved (quantiles + P(SPI <= -1))
- [ ] (L) Code and data frozen before forecasting
- [ ] `results/LIVE_MANIFEST.json` with SHA-256 of forecast, data, git commit
- [ ] Frozen release published before outcomes are known
- [ ] Wording: research on early-warning skill, not an official warning

## 7. Exposure layer
- [ ] Rainfed share of palay production per region from PSA
- [ ] Exposure = forecast P(drought) × rainfed share; ranking table
- [ ] Past-event check: flagged droughts vs rainfed/irrigated palay drops (association only)

## 8. Reproducibility and write-up
- [ ] Clean re-run from raw data reproduces all tables
- [ ] Limitations section (see `agent_rules.md`)
- [ ] Claims reviewed against `claims.md`
- [ ] References checked; unverified items marked "verify"
