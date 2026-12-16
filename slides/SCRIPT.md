# Presentation script: Super El Niño drought early warning (AI 201)

Canva deck: design DAHcY9Fs6WY (same text is in each slide's speaker notes).
Talk: 10 min + up to 2 min Q&A. Script: **996 words**, written for an unhurried pace: about **9:30 at 110 words/min**, **8:45 at 120**, slide changes included.
Numbers come from the paper tables and `results/` files; figures are made by `slides/make_slide_figures.py`.

## Time plan (weighted to the rubric: methodology 15, results 15, problem 8)

| # | Slide | Role in the story | Words | Time at 115 wpm |
|---|---|---|---|---|
| 1 | Title | Hook: the question | 41 | 0:20 |
| 2 | El Niño is here, rice is exposed | Problem and why now | 74 | 0:40 |
| 3 | Gap and questions | Gap, approach, Q1–Q4 | 73 | 0:40 |
| 4 | Two El Niños, two droughts | EDA: sets up the results | 76 | 0:40 |
| 5 | One pipeline, same rules for every model | Methodology end to end | 103 | 0:55 |
| 6 | Every forecast sees only the past | Leakage safeguards | 82 | 0:45 |
| 7 | How the study measures skill | Metrics, intuition first | 55 | 0:30 |
| 8 | Useful at 1 month, not at 3 | Result for Q1 | 103 | 0:55 |
| 9 | ONI helps or hurts by event | Result for Q2, explained by slide 4 | 114 | 1:00 |
| 10 | No stable regional ranking | Result for Q3 | 53 | 0:30 |
| 11 | Southern Mindanao is most exposed | Q4: live forecast and policy | 85 | 0:45 |
| 12 | What this pilot cannot claim | Limitations and next steps | 65 | 0:35 |
| 13 | So, can cheap models warn? | Back to the question; contributions | 72 | 0:40 |
| 14 | Thank you / Q&A | Prepared answers | — | Q&A |

Rehearse with a timer. If a run goes past 9:45, shorten slides 3 and 5 first (say less, not faster); keep the results on slides 8–11 intact.

---

## 1 · Title (0:20)
Good morning, everyone.
This talk asks one practical question.
When a Super El Niño arrives, can cheap ready-made AI models warn Philippine regions about drought in time?
And which rice areas should worry most?
→ Start with why this matters right now.

## 2 · El Niño is here, rice is exposed (0:40)
In November PAGASA announced a very strong El Niño. It will likely last into early 2027.
Rainfed rice is hit first. It has no irrigation to fall back on.
So local offices need a warning one to three months ahead.
The study does not forecast El Niño itself. It forecasts the local drought that follows. And it is research. PAGASA remains the official source of warnings.
→ So what tool could give that warning cheaply?

## 3 · Gap and questions (0:40)
One candidate is a time series foundation model.
Think of a large language model, but trained on time series instead of text.
It can forecast a series it has never seen, with no training. This is called zero-shot.
Does that work for Philippine drought in a Super El Niño year? This study tests it with four questions, against trained machine learning and simple baselines.
→ First, what did past Super El Niños actually do?

## 4 · Two El Niños, two droughts (0:40)
This map shows the drought index for every region in the last two Super El Niños. Brown means drier.
In 1997 to 98, on the left, more than half of all region-months were in drought.
In 2015 to 16 it was patchy. About one in six. Luzon dried first, Mindanao later.
Same kind of El Niño, two very different droughts. Keep this in mind for the results.
→ Next, how the study turned this data into forecasts.

## 5 · One pipeline, same rules for every model (0:55)
Here is the pipeline, from left to right.
Three data sources: ERA5 rainfall for 17 regions, the El Niño index called ONI, and rice data from the Philippine Statistics Authority.
Rainfall becomes SPI-3, a standard score for three months of rain. Zero is normal. Minus one or lower is drought.
Seven models compete: three foundation models, two trained models, and two baselines that set the bar.
Each gives nine quantiles, so the whole uncertainty range is scored.
The dark bar is the fairness rule. Same data and scoring for every model, and settings fixed before any test.
→ Fairness also needs a clean test.

## 6 · Every forecast sees only the past (0:45)
A test only means something if the model cannot peek at the answer. That is called leakage.
Here, the drought index is calibrated only on the 30 years before each event. The trained models learn only from earlier years.
At month t a model sees rainfall up to t, but ONI only up to the month before, because each ONI value uses the next month's ocean data.
And the live forecast was frozen before any outcome.
→ Now, how the study keeps score.

## 7 · How the study measures skill (0:30)
Two formulas matter most.
CRPS scores the whole forecast distribution. Sharp and right scores well. Confident and wrong is punished. Lower is better.
Skill compares a model with climatology, the historical average for that month. Above zero, the model adds value. Below zero, the average would have done better.
→ So, do the models add value?

## 8 · Useful at 1 month, not at 3 (0:55)
This answers question one. The black line is climatology.
At one month every model is above zero in both events. Around 0.3 to 0.4 in 2015 to 16, and around 0.5 in 1997 to 98.
But simply repeating the latest value does just as well in 1997 to 98, and the neutral year looks similar. So one-month skill is real but not special to El Niño.
At three months, no model beats climatology in 2015 to 16.
And the foundation models are about as good as LightGBM. Not better, but with no training at all.
→ Can the El Niño index push skill further?

## 9 · ONI helps or hurts by event (1:00)
Question two. It depends on the event.
For the trained models, ONI cut three-month skill by 0.7 to 0.8 in 2015 to 16, but raised it by about 0.3 in 1997 to 98. Foundation models were never clearly hurt.
Why the flip? Recall the drought map. With ONI the trained models predict drought at about 0.65 in both events. It is like an alarm that is almost always on.
In 1997 to 98 drought was everywhere, so the alarm was right. In 2015 to 16 it kept crying wolf.
So ONI shifts the level. It does not sharpen it. And that is two events, not a law.
→ Does skill also depend on the region?

## 10 · No stable regional ranking (0:30)
Question three. Each row is a region at three months. Blue is better than climatology.
In 1997 to 98 every region wins. In 2015 to 16 only two do. And the ranking changes between events.
So this pilot cannot yet say which regions to trust.
→ Now the forecast that matters most: this season's.

## 11 · Southern Mindanao is most exposed (0:45)
Question four. This one is not a backtest.
It was frozen and published on November 29, before any outcome.
The drought signal is strongest in southern Mindanao.
Exposure is the drought probability times the rainfed share of rice.
BARMM stands out at about 0.5, more than twice the next region.
SOCCSKSARGEN has the highest drought probability but ranks lower, because most of its rice is irrigated.
This is an association, not proof of crop loss. It will be scored around mid-2027.
→ Before concluding, the limits.

## 12 · What this pilot cannot claim (0:35)
What can this pilot not claim?
Two events are few, and the regions are correlated.
ERA5 rainfall is weaker in the tropics, and SPI ignores heat.
The foundation models may have seen this history in pretraining. That is why the live forecast matters. It is the one test they cannot have memorized.
The next steps follow from these limits.
→ So, back to the opening question.

## 13 · So, can cheap models warn? (0:40)
Can cheap ready-made models warn Philippine regions about drought?
Partly. At one month they are useful and match LightGBM, with no training. At three months, in 2015 to 16, none beats climatology. And the value of ONI depends on the kind of drought.
The study contributes a Philippine Super El Niño benchmark, a leakage-safe pipeline, and a published live forecast.
In the coming months the rain itself will grade it.
Thank you.

---

## Q&A: prepared answers
- **Only two events?** Yes. This is a pilot. The intervals describe noise inside each window, not other events. Results that flip sign are reported as flipping, not averaged away.
- **Do foundation models beat LightGBM?** There is no evidence that they are better. They are comparable. Chronos-2 is a little behind in one event.
- **Why not fine-tune them?** Fine-tuning needs a validation split from very little data and extra compute. It would also remove the point of testing cheap off-the-shelf models. It is listed as future work.
- **Is the backtest really zero-shot?** Not provably. Pretraining data may include this history. That is why the live forecast was frozen and released before any outcome.
- **Is the ONI comparison fair?** Not fully for TimesFM. Its covariate path needs future values, so the last known ONI is carried forward. Chronos-2 and Timestral take ONI natively.
- **Can ERA5 be trusted?** (Backup slide 16.) Annual rain before 1979 is lower than after it in 8 of 17 regions, all in Luzon; Mindanao shows no step. The 2015–16 reference (1985–2014) lies after the step; the 1997–98 reference (1967–96) straddles it for Luzon regions. CHIRPS is the planned cross-check.
- **Why SPI ≤ −1 as drought?** It is the standard SPI class boundary from McKee et al. (1993), used by the WMO SPI guide and the Copernicus drought observatories: −1.0 to −1.5 is "moderately dry". So it means moderate drought or worse, which happens in about 16% of normal months.
- **Why an alarm at 0.5?** It means drought is more likely than not. In the cost–loss model, 0.5 suits a user whose protection costs half the loss it avoids. No cost–loss ratio for rainfed rice was found, so it is a neutral default, not tuned. The Brier score and reliability curves do not depend on it.
- **Why CRPS and not just MAE?** CRPS scores the whole forecast range and is strictly proper, so a model cannot game it (Gneiting and Raftery 2007). With quantile forecasts it is twice the average pinball loss, so all seven models are scored the same way. Peirce is used instead of percent correct because a model that never warns would look good on percent correct.
- **Is this an official warning?** No. PAGASA is the authority. This is research on early-warning skill.

## Quality check (panelist and general-audience view)
- **Narrative:** problem → gap → EDA → method → leakage → metrics → three backtest results → live forecast → limits → answer to the opening question. Each script ends with a transition line.
- **Rubric coverage:** problem and objectives (slides 2–3), methodology (5–7, with the pipeline and leakage diagrams), results and interpretation (8–11, each tied to a question and explained), limitations kept separate from contributions (12 vs 13), time within 10 minutes.
- **Jargon:** foundation model, zero-shot, SPI, leakage, CRPS, skill and climatology are each explained in plain words before they are used.
- **Claims:** no claim to forecast El Niño, no "official warning", no "first" claim. Findings are stated per event; the live forecast is marked unscored.
- **Diagrams:** the pipeline and leakage diagrams match the code (`src/baselines_ml.py`, `src/run_tsfm.py`, `src/folds.py`, `src/spi.py`, `src/score.py`, `src/exposure.py`, `config/experiment.yaml`).
