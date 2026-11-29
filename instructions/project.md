# Project

**Working title:** Early Warning of Super El Niño Drought in the Philippines: Zero-Shot Time Series Foundation Models vs Machine Learning, with a Live Forecast of the 2026–27 Event

**One-line story:** A very strong El Niño is underway (PAGASA, Nov 4 2026: present now, likely peaking end-2026, persisting into H1 2027). Can cheap pretrained models give Philippine regions useful drought warning, and which rainfed-rice areas are most exposed?

**Deadline:** Dec 2, 2026 (AI 201 mini-project = pilot). Paper version afterwards.

## Research questions
1. In past Super El Niños (1982–83, 1997–98, 2015–16), how well do zero-shot TSFMs (Chronos-2, TimesFM 2.5, Timestral) forecast regional SPI-3 at 1–3 months, vs ML (LightGBM, random forest) vs baselines (climatology, persistence)?
2. Does adding ONI help, and does it help TSFMs or ML more?
3. Which regions get usable warning (drought detection better than climatology), and which rainfed-rice areas are most exposed?
4. Live test: what do the models forecast for Nov 2026 – Jan 2027, and how do they score once observed? (scoring happens after Dec 2)

These are hypotheses, not results. "No model beats climatology at 3 months" is a valid finding.

## Scope
**Essential (Dec 2)**
- 17 regions (`config/regions.yaml`), SPI-3, horizons 1–3 months
- Backtest event E2015 (2015–16) + NEUTRAL comparison
- Models: climatology, persistence, LightGBM, Chronos-2, TimesFM 2.5
- Runs: univariate and +ONI
- Metrics: MAE, CRPS, drought detection (hit rate, false alarm rate at SPI <= -1)
- Live forecast issued and timestamped (data through 2026-10)
- Exposure table: forecast drought probability × rainfed palay share by region

**Optional (cut first):** E1997, E1982 backtests; Timestral; random forest; province-level rice exposure map.

**Paper version (after Dec 2):** CHIRPS rainfall over rice areas, SPEI, all three events, significance tests / skill scores vs climatology, PAGASA outlook comparison, formal rainfed-vs-irrigated test, live-forecast scoring (mid-2027).

**Future work (not in scope for Dec 2):** fine-tuning TSFMs (e.g. LoRA) vs zero-shot. Needs more compute than MacBook/Colab CPU, a validation split from very little data, per-fold refits, and removes the "cheap off-the-shelf" premise of RQ1. If done later: train only on pre-event data, freeze settings before any test score.

Prefer the essential scope when time is short; ask before adding scope.

## Roadmap
| Date | Essential | Gate |
|---|---|---|
| Sun Nov 29 | Download W, ONI, PSA; build_monthly; check_data; install Chronos-2 + TimesFM, one test forecast each | GO from check_data by evening |
| Mon Nov 30 | folds, baselines + LightGBM, run_tsfm on E2015 + NEUTRAL (univariate, +ONI); score | Full E2015 table |
| Tue Dec 1 | Live forecast frozen + published; exposure table; figures; write methods/results | Live manifest exists |
| Wed Dec 2 | Intro, related work, limitations, references; clean re-run; submit | Submitted |

**Fallback:** if not scored end to end by Nov 30 night → Chronos-2 + LightGBM + climatology, univariate only, E2015 only, plus the live forecast.
