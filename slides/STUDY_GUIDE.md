# Study guide: explaining the Super El Niño project in class

Goal: be able to explain and defend the project in your own words. All numbers below come from the paper tables and the Canva package; check against paper/ before reciting.

## 0. The 30-second version (memorise this first)

"A very strong El Niño is underway. I tested whether cheap pretrained time-series models (Chronos-2, TimesFM, Timestral), with no training on my data, can forecast regional drought in the Philippines 1–3 months ahead, compared with LightGBM and simple baselines. Drought is SPI-3 ≤ −1. I backtested on the 2015–16 and 1997–98 El Niños plus a neutral window, then froze a live forecast for Nov 2026–Jan 2027 and timestamped it. Findings: all models beat climatology at 1 month, none did at 3 months in 2015–16, and adding ONI helps or hurts depending on the event. I do not forecast El Niño, and this is not an official warning."

## 1. Concepts you must be able to explain (one plain sentence each)

| Concept | Say it like this |
|---|---|
| SPI-3 | Rainfall summed over 3 months, compared with what is normal for that calendar month, expressed in standard deviations. ≤ −1 means drought. |
| Why a reference period | "Normal" has to be defined from past data only. I use the 30 years before each event, so the test event never defines its own normal. |
| ONI | The ocean temperature anomaly index for El Niño. It is an input, not something I forecast. |
| Zero-shot TSFM | A model pretrained on many time series, which I use to forecast without training or tuning on my data. |
| Origin and horizon | Origin t is the last month the model sees. Horizons are t+1, t+2, t+3. |
| Leakage | Any way the model could see information from the future. My four controls: SPI reference, inputs end at t, ONI lagged to t−1, ML refit only on pre-window data. |
| Climatology | The baseline forecast "it will be a normal year". Skill is measured against it. |
| MAE | Average size of the error of the median forecast. |
| CRPS | Error score for the whole probabilistic forecast (the quantiles), not just the median. Lower is better. |
| CRPS skill | 1 − (model CRPS / climatology CRPS). Positive means better than climatology, 0 means equal, negative means worse. |
| Hit rate / false alarm rate | Of real droughts, how many I flagged; of non-droughts, how many I wrongly flagged. |
| Peirce score | Hit rate minus false alarm rate. Zero means no skill over chance. |
| Block bootstrap | Resample 3-month blocks of origins to get a confidence interval, keeping the correlation between neighbouring months. |
| Exposure | Forecast drought probability × share of rainfed palay. Rainfed rice has no irrigation buffer. This is an association, not causation. |

## 2. The four things a grader is most likely to probe

1. **Is it really zero-shot, and is there leakage?** Answer from the controls in section 1. Be honest that pretraining data may include the test period. The live forecast is the clean test.
2. **Why did models fail at 3 months?** Seasonal rainfall is hard to predict from SPI history alone. Say "no model beat climatology at 3 months in 2015–16", and that this is a valid result.
3. **Why does ONI help in one event and hurt in another?** The trained +ONI LightGBM alarms widely. That pays off in 1997–98, when drought was widespread (120/187 three-month cases), and costs in 2015–16 (30/187). It describes two events, not a mechanism.
4. **Can this be used as a warning?** No. PAGASA is the authority. This is research on early-warning skill.

Full Q&A with numbers: slides/CANVA_DECK_PACKAGE.md, section 2.

## 3. Numbers to know cold

- 15/17, 17/17, 14/17 regions had SPI-3 ≤ −1 in 1982–83, 1997–98, 2015–16.
- 11 origins × 17 regions = 187 forecasts per cell.
- 1-month CRPS skill: 0.28–0.39 (2015–16), 0.50–0.55 (1997–98).
- 3-month, 2015–16: −0.16 to −0.04 (nobody beats climatology).
- ONI effect on LightGBM at 3 months: −0.73 (2015–16) vs +0.32 (1997–98).
- Live forecast: Nov mean P(drought) 0.28–0.37 vs 0.16 climatology; BARMM 0.69, R12 0.70.
- Exposure top: BARMM 0.498 (0.69 × 72% rainfed), then R09 and R08 at 0.187.

## 4. Two-day plan

**Today (Mon 30 Nov), about 3 hours**
1. 20 min: read section 0 and 1 above aloud until you can say them without looking.
2. 40 min: read paper/main.tex Introduction, Methods and Limitations. For each paragraph, say the point in one sentence.
3. 30 min: open paper/tab_skill.tex and tab_oni.tex. Close them and explain what each row and column means.
4. 30 min: run `python src/spi.py` and read src/spi.py and src/folds.py. You need to be able to say what each leakage assert protects.
5. 40 min: rehearse the deck once with a timer (target under 9:30), using the speaker notes in Canva.

**Tomorrow (Tue 1 Dec), about 2 hours**
1. 30 min: drill the Q&A in CANVA_DECK_PACKAGE.md. Answer each out loud before reading the answer.
2. 30 min: ask a friend or me to cross-examine you.
3. 30 min: second timed rehearsal. Cut anything you stumble on.
4. 30 min: read the limitations and "not allowed" claims in CLAUDE.md sections 3 and 13 so you never overclaim.

## 5. Safe answers when you do not know

- "I did not test that; it is in the next steps."
- "That would need the 2027 observations, so it is not scored yet."
- Never invent a number. Say "I'd have to check the table."
