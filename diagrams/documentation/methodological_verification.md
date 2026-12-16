# Methodological verification: Version C (hybrid) methodology figure

Layout version: large-text figure (canvas 11.0 x 9.0 in). Labels were shortened in that version; the trace below uses the current labels.

Source of truth: the code in `src/`, `config/`, `results/` and the manuscript `paper/main.tex` (checked 2026-12-08, repository HEAD `3c58f11`).
"Figure element" is the label as drawn in `methodology_hybrid.*`. Status: **verified** = found in code or manuscript and matches; **inferred** = follows from the code but is not stated in the manuscript; **simplified** = drawn more simply than the implementation.

## 1. Element-by-element trace

| Figure element | Source | Status |
|---|---|---|
| ERA5 daily rainfall, 1940 to 2026, 43 points, 17 regions | `config/regions.yaml` (counted: 17 regions, 43 points); `src/download_weather.py`; paper Sec. III-A (series ends 22 Nov 2026) | verified |
| ONI from NOAA CPC, monthly, from 1950 | `src/download_oni.py`; paper Sec. III-B | verified |
| PSA irrigated and rainfed palay, by province | `src/download_psa.py`, `src/build_psa_regions.py`; paper Sec. III-C | verified |
| Rainfed share = mean of 2021 to 2025, 17 regions, NCR has no data | `build_psa_regions.py` docstring; paper Sec. III-C | verified |
| ONI does not enter SPI-3 | `build_monthly.py` joins ONI as a separate column; `spi.py` takes precipitation only | verified |
| PSA data is not a forecast input | forecast code (`baselines_ml.py`, `run_tsfm.py`) reads `region_monthly.csv` only | verified |
| Panel B chain: daily, monthly total (kept if at least 90% of days), regional mean, 3-month rolling sum, gamma fit per calendar month, normal transform, drought if SPI-3 at most -1 | `build_monthly.py` steps 1 to 3; `spi.py` method 1 to 3; paper Eq. (1) | verified |
| 30-year reference ending before each window | `spi.reference_for`; manifest `spi_reference` = 1996-01 to 2025-12 for the live run | verified |
| Run 1 SPI-3 only, Run 2 SPI-3 + ONI | `config/experiment.yaml` `covariate_runs: [none, oni]` | verified |
| Climatology and persistence: rule-based, no ONI run | `baselines_ml.py`: baselines are written with run `none` only | verified |
| LightGBM and random forest: trained, ONI at lags 1 to 3 | `baselines_ml.py` `ONI_LAGS = [1, 2, 3]`; fitted once per event on targets before the window | verified |
| Foundation models: Chronos-2, TimesFM 2.5, Timestral, zero-shot | `config/experiment.yaml` (pinned revisions); `run_tsfm.py`; paper Table I | verified |
| "ONI: past covariate (TimesFM: last value held)" | `run_tsfm.py` docstring; paper Sec. II (TimesFM carries the last ONI forward) | verified |
| Quantiles 0.1 to 0.9, median as point forecast, P(SPI-3 <= -1) from quantiles | `experiment.yaml`; `score.py` (`prob_below`, interpolated, clipped to 0.05 to 0.95) | verified |
| Horizons 1, 2, 3 months | `experiment.yaml` | verified |
| Backtests: 1997-98, 2015-16, 2012-13 neutral | `experiment.yaml`; paper Sec. III-E; forecast files in `results/forecasts/` (no 1982-83 run) | verified |
| Timeline: inputs to t, targets t+1 to t+3 | `folds.py`; paper Sec. III-E | verified |
| Metrics shown: Accuracy (MAE, CRPS); Skill (vs climatology); Detection (hit, false alarm); Calibration (Brier, coverage). AUC, Peirce skill and 95% intervals are implemented but omitted from the figure for space | `score.py`, `bootstrap_ci.py` (95% percentile interval, block bootstrap), `calibration.py` | verified |
| Prospective: origin 2026-10, Nov 2026 to Jan 2027, freeze with SHA-256 | `live_forecast.py`; `results/LIVE_MANIFEST.json`; paper Sec. III-G | verified |
| "ML refitted on data to Oct 2026; foundation models not retrained" | `live_forecast.py` docstring ("ML is fitted on targets before the origin"); `run_tsfm.py` has no training path | verified |
| "Scored later, as ERA5 months arrive" | paper Sec. III-G (about mid-2027) | verified |
| Exposure = P(drought) x rainfed share; 16 regions ranked | `exposure.py` (`exposure_index = p_drought * rainfed_share`); `results/exposure_2026-10.csv` has 16 non-missing exposure values, NCR missing | verified |
| Safeguard 1: SPI reference ends before each window | paper Sec. III-E leakage control (1) | verified |
| Safeguard 2: inputs end at origin t; ONI up to t-1 | leakage controls (2) and (3); asserts in `folds.py` | verified |
| Safeguard 3: learned models fitted before the window; settings fixed | leakage control (4); `results/RULE4_CHECK.md` | verified |
| Safeguard 4: "self-tests: data after the origin altered, inputs unchanged" | `folds.py` line 165 assert; `instructions/methods.md`; paper Sec. III-E ("self-tests that change rainfall and ONI after the origin") | verified (self-tests, not a separate experiment) |
| Safeguard 5: live forecast frozen, SHA-256 manifest | `LIVE_MANIFEST.json`; paper Sec. III-G | verified |
| Not addressed: pretraining overlap, few independent events | paper Limitations ("may include weather series from the test periods ... not checked"; "very few independent Super El Nino events") | verified |
| Not addressed: data revisions and publication lag | no mention in the manuscript or code; ERA5 and ONI are used as final, current values | **inferred** (absence of handling) |

## 2. Simplifications in the drawing (not errors, but a reader should know)

1. **Exposure inputs.** The headline P in `exposure.py` is the equal-weight mean of LightGBM, Chronos-2 and TimesFM, univariate runs only (`HEADLINE`), averaged over Nov to Jan. The figure box says "P(drought)"; the caption states the three methods.
2. **ONI arrow.** One dashed arrow enters the framework frame. In the code only the learned models use ONI (not the baselines), and TimesFM receives it differently. This is stated inside the blocks, not by separate arrows.
3. **Rainfed versus irrigated association** (`psa_association.py`) uses PSA production and SPI-3 with a fixed 1991 to 2020 reference and is not a forecast input. It appears only as an output bullet, with no data arrow, to keep the PSA path separate from forecasting.
4. **Observed outcomes.** The backtest compares forecasts with observed SPI-3 from the same index (step 02). No arrow is drawn for this; the timeline shows "observed".
5. **Output strip** (median, quantile bar, shaded probability) is a schematic with invented bar heights. It contains no result.
6. **Evaluation metrics** are grouped and shortened for the larger type. Peirce skill, ROC AUC, the 95% bootstrap intervals, the 0.5 alarm threshold, region-level and ONI-effect analyses are in the paper and not shown.
7. **Event-window origins** (11 monthly origins per window, 187 cases) are not drawn.

## 3. Inconsistencies found between earlier diagrams, project notes and the code

| Where | Inconsistency | Resolution in this figure |
|---|---|---|
| Earlier Lucid diagram | "Seven methods ... each runs with and without El Nino strength" | Wrong for the two baselines, which have no ONI run. Fixed: baselines marked "ONI: not used". |
| Earlier Lucid diagram | "Retrain on data to Oct 2026" for the live forecast | Only the ML models are refitted. Foundation models are not trained; baselines have no fitted parameters beyond empirical quantiles. Fixed. |
| `CLAUDE.md` section 4 | Lists Timestral, random forest and the 1997-98 event as optional | The code, results and paper include all three. The figure follows the code. |
| `CLAUDE.md` section 4 | Lists 1982-83 as optional | Not run (paper Sec. III-E explains why). Not drawn. |
| Spec for this figure | "Future-data perturbation tests" | Exist as assertions and self-tests (`folds.py`), not as a separate experiment. Labelled "self-tests". |
| Spec for this figure | "Exact third foundation model" | Timestral (`mistralai/Timestral-209M`, pinned revision). |
| Paper / spec | "Publication availability and data revisions" as a limitation | Not discussed in the manuscript. Recommend adding one sentence to Sec. IV-B (Limitations) so the figure and text agree. |

## 4. Open items

- Whether the logos may be reproduced in a journal figure has not been checked. Verify permissions (NOAA and PSA marks are government emblems; the Copernicus Climate Change Service logo should follow its attribution guidance).
- The live forecast's manifest hash and release tag in the paper were not re-verified here.
