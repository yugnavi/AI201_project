# CLAUDE.md — Super El Niño Drought Early Warning (Philippines)

Guide for anyone (human or AI assistant) working in this repo. Read this first.

## 1. Project

**Working title:** Early Warning of Super El Niño Drought in the Philippines: Zero-Shot Time Series Foundation Models vs Machine Learning, with a Live Forecast of the 2026–27 Event

**One-line story:** A very strong El Niño is underway (PAGASA, Nov 4 2026: present now, likely peaking end-2026, persisting into H1 2027). Can cheap pretrained models give Philippine regions useful drought warning, and which rainfed-rice areas are most exposed?

**Deadline:** Dec 2, 2026 (AI 201 mini-project = pilot). Paper version afterwards.

## 2. Research questions

1. In past Super El Niños (1982–83, 1997–98, 2015–16), how well do zero-shot TSFMs (Chronos-2, TimesFM 2.5, Timestral) forecast regional SPI-3 at 1–3 months, vs ML (LightGBM, random forest) vs baselines (climatology, persistence)?
2. Does adding ONI help, and does it help TSFMs or ML more?
3. Which regions get usable warning (drought detection better than climatology), and which rainfed-rice areas are most exposed?
4. Live test: what do the models forecast for Nov 2026 – Jan 2027, and how do they score once observed? (scoring happens after Dec 2)

Hypotheses, not results. "No model beats climatology at 3 months" is a valid finding.

## 3. Claims — allowed and not allowed

- DO NOT claim to forecast El Niño. ENSO is forecast by climate agencies; we forecast its local drought impact, using ONI as an input.
- DO NOT present forecasts as official warnings. PAGASA is the authority. This is research on early-warning skill.
- DO NOT claim "first TSFM drought forecasting": KDD 2026 (lightweight wrappers for regional drought) and IJCAI 2026 exist.
- DO claim: Philippine, Super-El-Niño-focused benchmark of TSFMs vs ML, with a timestamped live forecast and a rainfed-rice exposure layer.
- Call it "drought early warning", not "rice yield prediction".

## 4. Scope

**Essential (Dec 2)**
- 17 regions (config/regions.yaml), SPI-3, horizons 1–3 months
- Backtest event E2015 (2015–16) + NEUTRAL comparison
- Models: climatology, persistence, LightGBM, Chronos-2, TimesFM 2.5
- Runs: univariate and +ONI
- Metrics: MAE, CRPS, drought detection (hit rate, false alarm rate at SPI <= -1)
- Live forecast issued and timestamped (data through 2026-10)
- Exposure table: forecast drought probability × rainfed palay share by region

**Optional (cut first)**
- E1997, E1982 backtests; Timestral; random forest
- Province-level rice exposure map

**Paper version (after Dec 2)**
- CHIRPS rainfall over rice areas, SPEI, all three events, significance tests / skill scores vs climatology, PAGASA outlook comparison, formal rainfed-vs-irrigated test, live-forecast scoring (mid-2027)

**Future work (not in scope for Dec 2)**
- Fine-tuning the TSFMs (e.g. LoRA) and comparing fine-tuned vs zero-shot. Out of scope now: needs GPU/extra compute beyond MacBook/Colab CPU, a validation split from very little data (17 regions, few events), and per-fold refits; it also removes the "cheap off-the-shelf" premise of RQ1. If done later: train only on data before each event window, freeze all settings before any test score (rules 4 and 5), and report against zero-shot and LightGBM.

## 5. Data

| ID | Source | Script | Notes |
|---|---|---|---|
| W | Open-Meteo Historical Weather API, ERA5 only, daily precip + mean temp, 1940→ | `src/download_weather.py` | No key (non-commercial). Credit Copernicus. Region = mean of 1–3 points (approx. city coords; replace with rice-area centroids later) |
| ONI | NOAA CPC `oni.ascii.txt` | `src/download_oni.py` | Season mapped to centre month |
| PSA | OpenStat matrix 2E4EVCP0: palay by ecosystem (irrigated/rainfed), quarter, province, 1987–2025 | `src/download_psa.py` | API path unverified; manual steps in the script. Max 100,000 cells per query → select only irrigated + rainfed palay, quarters |

**Known issues — handle, don't hide**
- ERA5 rainfall is less reliable in the tropics and before ~1979. State it; CHIRPS in the paper.
- Province boundaries change over time (OpenStat footnotes). Aggregate PSA data to regions consistent with config/regions.yaml.
- Negros Island Region: Bacolod point in R06, Dumaguete in R07 (pre-2024 regions). Document in methods.
- Latest PSA year is preliminary.

**First run (go/no-go):** `python src/check_data.py` → `results/data_check.txt`. GO if: no large gaps, and most regions show SPI-3 <= -1 during 1997–98 and 2015–16. If almost none do, STOP: check units/aggregation before modelling.

## 6. Leakage rules (non-negotiable)

1. **SPI reference:** fitted only on the 30 years before each event window (`spi.reference_for`). Never on the full series.
2. **Origins:** inputs end at origin month t; targets are t+1..t+3.
3. **ONI lag:** ONI for month m uses SST from m+1, so at origin t use ONI up to t-1 only.
4. **ML models** are refitted per fold on data before the window; no tuning on test windows. TSFM settings fixed before any test score.
5. **Live forecast:** freeze code + data hash, then forecast. Never edit after observing outcomes.

## 7. Evaluation

- Origins: every month in each event window (config/experiment.yaml `events`).
- Point forecast = median; quantiles 0.1–0.9.
- Metrics: MAE, CRPS; detection at SPI <= -1 (hit rate, false alarm rate, and Peirce/Hanssen-Kuipers skill if time).
- Headline table: skill relative to climatology, by horizon × event × model, univariate vs +ONI.
- Report per region too; regional differences are the policy result.

## 8. Live forecast protocol

1. Data through 2026-10 (`live.data_through`); run `check_data.py` → READY.
2. Fit/forecast all essential models; save `results/live_forecast_2026-10.csv` (region, target month, model, quantiles, P(SPI <= -1)).
3. Record SHA-256 of the forecast file, data files and git commit in `results/LIVE_MANIFEST.json`.
4. Publish the frozen release (GitHub release now; Zenodo DOI when possible) BEFORE outcomes are known.
5. Score later as ERA5 months arrive; never modify the frozen file.

## 9. Policy layer

- Lead time: at which horizon does each model still detect droughts better than climatology, per region?
- Exposure: forecast P(drought) × rainfed share of palay production (PSA) → priority ranking/map.
- Check: did past flagged droughts coincide with rainfed (not irrigated) palay drops? Association only.
- Recommendations: advisory timing, regions to prioritise (irrigation, seeds, crop insurance), feasibility of low-cost TSFMs for local offices.

## 10. Layout

```
drought-superelnino/
├── CLAUDE.md
├── requirements/base.txt          # + chronos.txt, timesfm.txt, timestral.txt (own venvs: .venv-chronos, .venv-timesfm, .venv-timestral)
├── config/regions.yaml            # region points
├── config/experiment.yaml         # events, horizons, models, live settings
├── data/raw/{weather,oni,psa}/    # never edited; MANIFEST.json for weather
├── data/processed/region_monthly.csv
├── src/
│   ├── download_weather.py  download_oni.py  download_psa.py
│   ├── build_monthly.py     # daily -> monthly regional series (+ONI)
│   ├── spi.py               # leakage-free SPI (self-test: python src/spi.py)
│   ├── check_data.py        # go/no-go
│   ├── build_psa_regions.py # PSA provinces -> 17 regions, rainfed share (exposure input)
│   ├── folds.py             # origins + leakage asserts + shared forecast schema (self-test: python src/folds.py)
│   ├── baselines_ml.py      # climatology, persistence, LightGBM, random forest (OOB-residual quantiles); --selftest
│   ├── run_tsfm.py          # --model chronos2|timesfm|timestral [--oni] [--smoke]
│   ├── score.py             # MAE, CRPS, detection, skill vs climatology; --selftest
│   └── live_forecast.py     # TODO: frozen live run + LIVE_MANIFEST.json
└── results/
```

Each TSFM runs in its own virtual env; all write forecasts in one parquet schema
(region, origin, target_month, horizon, model, run, q0.1..q0.9); scoring runs once in base env.

## 11. Commands

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/base.txt
python src/spi.py                       # self-test
python src/download_weather.py --test   # connectivity
python src/download_weather.py          # ~45 points x 9 chunks; resumable
python src/download_oni.py
python src/download_psa.py              # or manual steps in the docstring
python src/build_monthly.py
python src/check_data.py                # read results/data_check.txt before continuing
python src/build_psa_regions.py         # PSA -> regions, rainfed share

# model code: self-tests (synthetic data, no downloads needed except TSFM weights)
python src/folds.py && python src/score.py --selftest && python src/baselines_ml.py --selftest
python -m venv .venv-chronos && .venv-chronos/bin/pip install -r requirements/chronos.txt
python -m venv .venv-timesfm && .venv-timesfm/bin/pip install -r requirements/timesfm.txt \
    && .venv-timesfm/bin/pip install "timesfm @ git+https://github.com/google-research/timesfm.git"
.venv-chronos/bin/python src/run_tsfm.py --model chronos2 --smoke [--oni]
.venv-timesfm/bin/python src/run_tsfm.py --model timesfm  --smoke [--oni]

# real runs (after check_data = GO), one parquet per model/event/run in results/forecasts/
.venv/bin/python src/baselines_ml.py --event E2015
.venv-chronos/bin/python src/run_tsfm.py --model chronos2 --event E2015 [--oni]
.venv-timesfm/bin/python src/run_tsfm.py --model timesfm  --event E2015 [--oni]
.venv/bin/python src/score.py results/forecasts/*.parquet     # -> results/scores/
```

Method notes (fixed before any test score): TSFM context = 240 months of SPI-3; ML = pooled-over-regions
LightGBM quantile models, fixed hyperparameters, fitted once per event on targets before the window.
TimesFM +ONI is NOT native: its covariate path needs future covariates, so the last known ONI (t-1) is carried
forward over the horizon; Chronos-2 and Timestral take ONI as a native past covariate. Report this asymmetry.
Random forest: 300 trees, min_samples_leaf=20, quantiles = point + OOB-residual quantiles (training data only).

## 12. Roadmap

| Date | Essential | Gate |
|---|---|---|
| Sun Nov 29 | Download W, ONI, PSA; build_monthly; check_data; install Chronos-2 + TimesFM, one test forecast each | GO from check_data by evening |
| Mon Nov 30 | folds, baselines + LightGBM, run_tsfm on E2015 + NEUTRAL (univariate, +ONI); score | Full E2015 table |
| Tue Dec 1 | Live forecast frozen + published; exposure table; figures; write methods/results | Live manifest exists |
| Wed Dec 2 | Intro, related work, limitations, references; clean re-run; submit | Submitted |

**Fallback:** if not scored end to end by Nov 30 night → Chronos-2 + LightGBM + climatology, univariate only, E2015 only, plus the live forecast.

## 13. Limitations to state

ERA5 tropical rainfall bias; 1–3 sample points per region; few independent Super El Niño events; SPI ignores temperature (SPEI later); PSA exposure is association, not causation; live forecast covers one event.

## 14. Rules for AI assistants here

- Follow sections 3 and 6 exactly; refuse changes that break leakage rules and say why.
- Never invent data, results, citations or model capabilities; mark unverified items "verify".
- Prefer the essential scope when time is short; ask before adding scope.
- Report honestly when TSFMs (or everything) lose to climatology.
- Code must run on a MacBook (CPU/MPS) or Colab CPU.
