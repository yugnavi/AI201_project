<!-- DRAFT. Bracketed [..] = number or fact still to fill; "(verify)" = not yet checked against a source.
     Results are NOT stated here. Everything below describes what the code in this repo does. -->

# Methods

## 1. Scope and framing

We study whether pretrained time-series foundation models (TSFMs), used zero-shot, give useful short-lead
warning of regional drought in the Philippines during Super El Niño years, compared with a trained machine-learning
model and with simple baselines. We do not forecast El Niño itself: ENSO forecasting belongs to climate agencies,
and we only use the observed Oceanic Niño Index (ONI) as an optional input. Our forecasts are research
outputs on early-warning skill, not official warnings; PAGASA is the national authority.

## 2. Data

**Rainfall and temperature.** Daily precipitation and mean temperature come from the ERA5 reanalysis through the
Open-Meteo Historical Weather API (non-commercial use, no key), requested with a single model (ERA5) for the whole
series so that 1940 and 2026 are comparable. Series run from 1940-01-01 to 2026-11-22 [verify final end date]. Contains
modified Copernicus Climate Change Service information; the authors are responsible for any use of it.
Each of the 17 regions in `config/regions.yaml` is represented by 1–3 sample points (43 points in total, approximate
city or rice-area coordinates, listed in Table [A1]). The regional monthly series is the mean of its points' monthly
totals. A month is kept only if at least 90% of days are present at every point; otherwise it is missing.
We use the 17 long-standing regions so that the series is consistent back to 1940. The Negros Island Region (re-created
in 2024) is not used: Bacolod is kept in Region VI and Dumaguete in Region VII.

**ENSO index.** ONI from NOAA CPC (`oni.ascii.txt`), 1950 onward. ONI is a 3-month running mean, so each seasonal
value is assigned to its centre month. ONI for month *m* uses sea-surface temperature through month *m*+1, so we
only allow ONI up to *t*−1 at forecast origin *t* (Section 5).

**Rice exposure.** Philippine Statistics Authority (PSA) OpenStat table "Palay and Corn: Volume of Production by
Ecosystem/Croptype, by Quarter, ... by Region and by Province" (matrix 2E4EVCP0), irrigated and rainfed palay only,
1987–2026. Provinces are summed to our 17 regions; the sums match PSA's own regional rows in the reference years
checked (2005, 2010, 2015, 2020; `results/psa_check.txt`). NCR has no palay rows, so no exposure value is reported for
it. Rainfed share is rainfed production divided by irrigated plus rainfed production, averaged over the complete
years 2021–2025. The latest PSA year is preliminary and is not used for the share. Some province changes are not yet
handled (Sulu is listed under both Region IX and BARMM in different years; Cotabato City and Maguindanao splits) [verify].

## 3. Drought index

We forecast the 3-month Standardized Precipitation Index (SPI-3). Monthly precipitation is summed over a rolling
3-month window ending at month *t*. For each calendar month separately, a gamma distribution (location fixed at 0)
is fitted to the positive window sums in a reference period, with the share of zero sums handled as a point mass,
and the cumulative probability is transformed to a standard normal score (McKee et al., 1993). A region-month is a
drought if SPI-3 ≤ −1 (moderate drought or worse).

**Reference period.** The reference is the 30 calendar years before the year in which each event window starts
(for the 2015–16 event: 1985–2014). It is never fitted on the full series. Observed SPI used to score a fold is computed
with the same reference as that fold.

## 4. Experimental design

**Events.** Backtest windows: the 2015–16 Super El Niño (origins 2015-07 to 2016-05; essential) and a neutral
comparison window (origins 2012-07 to 2013-05). The 1982–83 and 1997–98 events are configured but are not part of the
essential analysis [update if run]. Windows cover onset to the following dry season.

**Origins and horizons.** A forecast is issued at every month *t* in a window. It uses SPI-3 through *t* and ONI through
*t*−1, and predicts SPI-3 at *t*+1, *t*+2 and *t*+3. Forecasts are probabilistic: quantiles 0.1 to 0.9 in steps of 0.1;
the point forecast is the median.

**Models.**

| Model | Type | Notes |
|---|---|---|
| Climatology | baseline | Empirical quantiles of reference-period SPI for the target calendar month, per region |
| Persistence | baseline | Last SPI value plus empirical quantiles of persistence errors at that horizon (pooled over regions, training period only) |
| LightGBM | ML | One quantile model per run, horizon and quantile level; pooled over regions; fixed hyperparameters (150 trees, learning rate 0.05, 15 leaves) |
| Random forest | ML | 300 trees, minimum leaf size 20; point forecast is the tree mean, quantiles are the point plus empirical quantiles of out-of-bag residuals (training data only) |
| Chronos-2 | TSFM, zero-shot | `amazon/chronos-2`, chronos-forecasting 2.3.2 |
| TimesFM 2.5 | TSFM, zero-shot | `google/timesfm-2.5-200m-pytorch`, timesfm package 3.0.2 |
| Timestral-209M | TSFM, zero-shot | `mistralai/Timestral-209M`, used under its modified-MIT license (verify current license terms) |

ML features are SPI at lags 0, 1, 2, 3, 5, 8 and 11 and the sine and cosine of the calendar month; the +ONI run adds
ONI at lags 1–3. TSFMs receive the last 240 months of SPI-3. No model is fine-tuned. Context length, hyperparameters
and all other settings were fixed before any test score was computed and were not changed afterwards.

**With and without ONI.** Each trained or foundation model is run twice: SPI only, and SPI plus ONI.
Chronos-2 and Timestral receive ONI natively as a past-only covariate (value at the origin month missing). TimesFM 2.5
has no past-only covariate mode: its covariate path requires values over the forecast horizon, which are unknown at the
origin, so we carry the last known ONI (*t*−1) forward over the horizon. The "+ONI" comparison is therefore not the
same treatment for all models.

## 5. Leakage controls

1. The SPI reference ends before the first origin of every window.
2. Inputs end at the origin month *t*; targets are *t*+1 to *t*+3.
3. ONI at origin *t* is limited to month *t*−1.
4. ML models are fitted once per event on rows whose target month is before the window starts, with no tuning on test
   windows. TSFM settings are fixed beforehand.
5. The live forecast is produced from frozen code and data (Section 7).

These rules are enforced by assertions when folds are built, and by self-tests that change post-origin precipitation
and ONI and check that forecasts do not change (`src/folds.py`, `src/baselines_ml.py`).

## 6. Evaluation

- **MAE** of the median forecast.
- **CRPS**, approximated from the nine quantiles as twice the mean pinball loss. With only quantiles 0.1–0.9 this
  ignores the tails and slightly overstates CRPS for well-calibrated forecasts; it is used only for comparison between models.
- **Skill relative to climatology:** 1 − score(model) / score(climatology), by horizon, event, model and run.
  Positive means better than climatology.
- **Drought detection** at SPI ≤ −1: P(SPI ≤ −1) is read off the forecast quantile function by interpolation
  (clipped to 0.05–0.95); an alarm is raised when it is at least 0.5 (fixed before scoring). We report hit rate, false alarm
  rate and the Peirce (Hanssen–Kuipers) score. Climatology never reaches the alarm threshold, so detection
  numbers are informative only for the other models.
- Results are reported by region as well as pooled, because regional differences are the policy-relevant output.
- No significance tests are run in this version [paper version: bootstrap over origins and regions].

## 7. Live forecast protocol

With data through 2026-10, we forecast SPI-3 for November 2026 to January 2027 (horizons 1–3) for every region and
model, and record P(SPI ≤ −1). Before outcomes are known we freeze the code and data, record SHA-256 hashes of the
forecast file, the data files and the code version in a manifest, and publish the frozen release with a timestamp.
Scoring is done later as ERA5 months become available (about mid-2027); the frozen file is never modified. [Fill in
release URL/DOI and manifest hash when done.]

## 8. Exposure layer

Exposure is the product of forecast drought probability and rainfed share of palay production, per region, to
rank where a drought forecast matters most for rainfed rice. This is an association with water source, not a
yield prediction or causal claim, and we call the output drought early warning, not rice yield prediction.

---

# Limitations

**Data**
- ERA5 rainfall is less reliable in the tropics than temperature and is less reliable before about 1979. We have no
  gauge or satellite check in this version (CHIRPS is planned for the paper version). Error in the reference period
  affects SPI directly, including before 1979 for the 1982–83 event.
- Each region is represented by 1–3 points, not area averages over rice areas. Regional SPI may not represent the
  rainfed rice districts. Point coordinates are approximate.
- Province boundaries change over time. We map to the 17 pre-2024 regions; Negros Island Region is split back into
  Regions VI and VII, and some splits (Sulu, Cotabato City, Maguindanao) are not yet verified.
- The latest PSA year is preliminary, and rainfed share uses 2021–2025 only; shares may differ in the past events.
- [Only N of 17 regions were available when results were produced; update when the full set is in.]

**Design**
- Very few independent Super El Niño events. The pilot analysis has one El Niño window and one neutral window; regions
  within a window are strongly correlated, so the effective sample is much smaller than the number of forecasts, and
  the number of drought cases per horizon is small (single digits to low teens). Differences between models are small
  and untested for significance.
- SPI-3 windows overlap: SPI-3 at *t*+1 shares two of three months of rainfall with SPI-3 at *t* (one month at
  *t*+2). Some 1–2-month skill, including in the neutral window, may reflect this overlap and not El Niño-specific
  predictability. The neutral comparison is there to check this.
- SPI ignores temperature and evaporation. During a warm El Niño, SPEI may show more severe drought; SPEI is planned for the
  paper version.
- Fixed alarm threshold (0.5) and a coarse probability estimate from nine quantiles; detection skill depends on both.
- ML models are pooled across regions with a single model per horizon and quantile; region-specific models might behave
  differently.
- Models are used zero-shot or with fixed hyperparameters. Fine-tuning the TSFMs (for example LoRA) and
  comparing fine-tuned with zero-shot is left to future work: it requires compute beyond a laptop or Colab CPU and a
  validation split from very little data. This is also why the study targets the "cheap, off-the-shelf" use case.
- The "+ONI" runs are not like-for-like across models (Section 4): TimesFM uses ONI persistence, Chronos-2 and
  Timestral use a native past-only covariate. In the pilot, the effect of ONI differs in sign between the El Niño and
  neutral windows, so we do not draw a conclusion about ONI from a single event.
- Results depend on the model versions and settings recorded in Section 4 and may change with later releases.

**Interpretation**
- Exposure is an association between forecast drought and water source, not causation. We do not estimate yield loss.
- The live forecast covers a single event and is scored only after mid-2027; it is not evidence of general skill.
- This is research, not an operational warning system and not a replacement for PAGASA outlooks.

---

# References to verify before submission (do not cite from memory)

- McKee, Doesken & Kleist (1993), SPI. [check page/volume]
- Hersbach et al. (2020), ERA5. [check]
- Open-Meteo Historical Weather API (Zippenfenig, 2023). [check citation form]
- Chronos-2, TimesFM 2.5, Timestral model cards and technical reports. [Timestral tech report "coming soon" per model card]
- Gao, W., Li, J., Liu, L., Le, T. D., Liu, J., Zhao, Y., Chen, Y. "Lightweight Wrappers for Adapting Time Series Foundation Models to Regional Drought Forecasting", KDD '26 (poster), arXiv:2607.17511. [found by web search; only the abstract-level summary was seen; read the paper before describing it in detail]
- "PhyTTA: Physics-Informed Test-Time Adaptation of Foundation Models for Regional Drought Prediction", IJCAI 2026, pp. 7147-7155, doi:10.24963/ijcai.2026/795. [found by web search; authors and results not yet read]
- Possibly related: "Residual-Guided Multi-Resolution Refinement of Foundation Models: A Case Study in Drought Forecasting", arXiv:2607.17507. [venue unconfirmed; do not cite as KDD/ICML until checked]
- Do not claim "first TSFM drought forecasting".
- PSA OpenStat table 2E4EVCP0; PAGASA advisory of 4 Nov 2026 [check].
