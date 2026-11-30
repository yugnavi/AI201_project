# Slide outline: AI 201 final presentation (10 min talk + 2 min Q&A)

Audience: AI 201 instructor and classmates (graduate level, not climate specialists).
All numbers come from `paper/main.tex` and `paper/numbers.txt`. If a number changes there, change it here.
Rubric weights: problem 8, methodology 15, results 15, organisation/time 5, Q&A 7.

Time budget: 9:55 for 10 slides. One idea per slide. Keep text short and let the figures carry the results.

---

## 1. Title (0:20)
- Early Warning of Super El Niño Drought in the Philippines: Zero-Shot Time Series Foundation Models vs Machine Learning
- Name, program, date (2 Dec 2026)
- One line to say: "Can cheap, ready-made forecasting models warn Philippine regions of drought, and who is most exposed?"

## 2. Problem and motivation (1:00) [rubric: problem 8]
- A "very strong" El Niño is active now; PAGASA (4 Nov 2026) expects a peak by end-2026 and persistence into H1 2027
- Dry spells hurt rainfed rice; offices need warning with enough lead time
- Idea to explain in one sentence: a foundation model is trained once on many kinds of series and forecasts a new series with no training (zero-shot); it could run on a laptop
- Scope box (say it out loud): we forecast the local drought impact, not El Niño itself; research, not an official warning (PAGASA is the authority)

## 3. Objectives and approach (0:40)
- Four questions: (1) skill at 1–3 months vs ML and baselines; (2) does ONI help, and whom; (3) which regions get usable warning; (4) what do models say for Nov 2026–Jan 2027
- Target: SPI-3 (3-month rainfall anomaly, drought = SPI ≤ −1), 17 regions, horizons 1–3 months
- Models (one compact table): Chronos-2, TimesFM 2.5, Timestral (zero-shot) | LightGBM, random forest | climatology, persistence; each with and without ONI
- Say: "'No model beats climatology at 3 months' was an allowed answer"

## 4. Data and experimental design (0:50) [rubric: methodology 15]
- Data: ERA5 rainfall (Open-Meteo), NOAA ONI, PSA palay by irrigated/rainfed
- Events: 2015–16 and 1997–98 Super El Niños + one neutral window; 11 origins each, 187 forecasts per cell
- Leakage rules, 4 bullets: SPI reference = 30 years before each window; inputs end at origin t; ONI only up to t−1; ML refit per event, no tuning on test windows
- Metrics: CRPS skill vs climatology, drought hit/false-alarm, Brier, block-bootstrap CIs
- Say: the live forecast was frozen (SHA-256 manifest + GitHub release) before outcomes

## 5. Result 1: skill at 1–3 months (1:30) [rubric: results 15]
- Figure: `paper/figures/fig_skill_horizon.pdf`
- 1 month: every model beats climatology in both events (CRPS skill 0.28–0.39 in 2015–16, 0.50–0.55 in 1997–98)
- Caveat, in the same breath: persistence matches the best models in 1997–98, and the neutral window gives similar 1-month skill (0.23–0.31), so this is not El Niño-specific
- 3 months: no model beats climatology in 2015–16; pooled over both events, none without ONI does
- Foundation models vs LightGBM: comparable (not better), Chronos-2 somewhat behind in 2015–16

## 6. Result 2: effect of ONI (1:30)
- Figures: ONI-effect table (`tab_oni`) and `paper/figures/fig_reliability.pdf`
- The effect flips with the event: LightGBM/random forest at 3 months −0.73/−0.78 in 2015–16, +0.32/+0.28 in 1997–98; pooled, not different from zero
- Foundation models: never clearly negative; pooled +0.11 to +0.22 at 3 months
- Why: the trained ONI runs forecast drought with probability ≈ 0.65 in both events, but drought was 16% of cases in 2015–16 and 64% in 1997–98. Detection stays weak (Peirce ≈ 0.1). It is a level shift that pays off only when drought is widespread
- Say: "this is a statement about two events, not a law"

## 7. Which regions? (0:35)
- Figure: `paper/figures/fig_region_heatmap.pdf` (or one sentence only if time is short)
- Regional skill ranking does not carry over between events (Spearman −0.01, −0.44, 0.08 at 1–3 months)
- At 3 months, 2 regions beat climatology in 2015–16 and all 17 in 1997–98
- Takeaway: no region-specific warning can be built from this pilot

## 8. Live forecast and exposure (1:30)
- Table: top rows of `paper/tab_exposure.tex` (rank, region, P, climatology P, rainfed share, index); optional map from `results/forecast_plots/`
- Drought signal concentrated in southern Mindanao: BARMM and SOCCSKSARGEN have P ≥ 0.5 in every learned-model run at 1–2 months
- Exposure = P × rainfed share: BARMM first (index 0.50 vs 0.19 for the next two), then Zamboanga, Eastern Visayas, Caraga, Western Visayas
- Share and volume order differ (Western Visayas: 5th by index, 2nd by volume)
- LightGBM/RF with ONI flag all 17 regions for Jan 2027: the backtest over-warning pattern, excluded from the ranking
- Supporting evidence, one line: after dry quarters rainfed palay fell more than irrigated (0.155 log points per SPI unit, bootstrap 0.09–0.23); an association only
- Not yet scored: scoring comes after mid-2027

## 9. Limitations (0:40)
- Few independent events (2 + 1 neutral), regions strongly correlated
- ERA5 tropical rainfall is less reliable; 1–3 points per region
- SPI ignores temperature; SPI-3 overlap builds in part of the 1–2 month skill
- TimesFM +ONI is not like-for-like with the other two foundation models
- Backtests may not be fully zero-shot (pretraining data not checked); the live forecast is the only clean test

## 10. Conclusions and future work (0:40)
- Take-home 1: ready-made models are comparable to LightGBM, useful at one month, and no better than climatology at three months
- Take-home 2: ONI helps or hurts depending on the event; with trained models it mostly shifts the level
- Take-home 3: a timestamped live forecast points at southern Mindanao, with BARMM first for rainfed-rice exposure
- Future: CHIRPS over rice areas, SPEI, PAGASA outlook comparison, 1982–83 event, fine-tuning, live scoring mid-2027
- End on the scope line: research on early-warning skill, not an official warning

---

## Backup slides (for Q&A; do not present)
| ID | Slide | Answers |
|---|---|---|
| B1 | Neutral window vs 2015–16 skill, SPI-3 overlap explanation | "Why does skill look good at 1 month?" |
| B2 | Leakage controls and the self-tests (change rainfall/ONI after origin, forecasts unchanged) | "How do you know there is no leakage?" |
| B3 | Rule 4 check: final code re-run on the first 11-region data, forecasts identical | "Did you tune after seeing results?" |
| B4 | Reliability and interval coverage (80% interval covers 45–55% at 3 months in 1997–98) | "Are the probabilities trustworthy?" |
| B5 | Detection table (hit/false alarm/Peirce) | "Does it actually catch droughts?" |
| B6 | Why not fine-tune (compute, tiny validation split, breaks the "off-the-shelf" premise) | "Why zero-shot only?" |
| B7 | ERA5 reliability, CHIRPS plan | "Can you trust ERA5 rainfall?" |
| B8 | Exposure by share vs volume, rainfed-share caveats (Sulu/Cotabato) | "How robust is the ranking?" |
| B9 | Block bootstrap and no multiple-comparison adjustment | "How significant is this?" |

## Prepared answers (one or two sentences each)
- **Two events?** Right: it is a pilot. Intervals describe noise inside each window, not other events, and results that flip sign (ONI) are reported as flipping, not averaged away.
- **Why does ONI flip?** The trained models forecast the same dry probability in both events; widespread drought rewards that, patchy drought punishes it. Whether seasonal regional ENSO effects explain it was not tested.
- **Do foundation models beat LightGBM?** No evidence of better; comparable in most paired comparisons, Chronos-2 behind in one event.
- **Why trust the live forecast?** Code and data hashes are in `LIVE_MANIFEST.json` and the release was published before outcomes; it cannot have been seen in pretraining. It is still one event and is not scored yet.
- **Is this an official warning?** No. PAGASA is the authority; this is research on early-warning skill.

## Production notes
- Slide count: 10 main + backups. Do not add a Related Work slide; mention Gao et al. (KDD 2026) and PhyTTA (IJCAI 2026) in one sentence on slide 2 or 3 as "not the first TSFM drought work".
- Reuse paper figures at slide size; one figure per results slide; no more than 4 bullets visible at a time.
- Rehearse with a timer: slides 5, 6 and 8 carry the grade, so protect their time.
- Read the three abstract-only papers (Gao et al., PhyTTA, Lyon and Camargo) before presenting, in case someone asks about them.
