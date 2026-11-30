# Canva deck package: Super El Niño drought early warning

Editable Canva design: https://www.canva.com/d/x6StrhlQPQNaYnI (view: https://www.canva.com/d/jxk3-papVBCYJO0)
Design ID DAHcY9Fs6WY, 11 pages, 16:9 (1920x1080). Speaker notes (script, takeaway, duration, transition) are stored in Canva on every slide.
Prepared 2026-11-30. Slides 1-10 are presented; slide 11 (references and image credits) is a backup.

## 1. Timing summary (target <= 9:30)

| Slide | Topic | Time |
|---|---|---|
| 1 | Title and research question | 0:30 |
| 2 | Motivation and context | 0:50 |
| 3 | Data and SPI-3 | 1:00 |
| 4 | Forecast design and leakage controls | 1:00 |
| 5 | Models | 0:50 |
| 6 | Evaluation | 0:45 |
| 7 | Backtest results | 1:20 |
| 8 | ONI effect and regions | 1:05 |
| 9 | Live forecast and exposure | 1:10 |
| 10 | Limitations, conclusions, next steps | 0:45 |
| | **Total** | **9:15** |

These are estimated speaking times from the written scripts (about 150 words per minute). Rehearse once with a timer; the estimate has not been measured.

## 2. Likely questions and evidence-based answers

1. **Is the backtest really zero-shot?** Not provably. No fine-tuning was done and settings and revisions are pinned, but pretraining data may include weather series from the test periods; this was not checked (paper, Limitations). The live forecast is the only test that cannot have been in pretraining.
2. **Why only two El Niño events plus one neutral window?** 1982-83 is not run: ERA5 rainfall is less reliable before about 1979 and the foundation models need 240 months of context. Results that flip sign between events (ONI effect on LightGBM, -0.73 vs +0.32 at 3 months) cannot be summarised by one number.
3. **Are model differences significant?** Not tested between models. Intervals (95% block bootstrap over origin months) exist for skill and for the ONI effect (results/scores/bootstrap_*_block3.csv, paper/tab_oni.tex). With 11 origins per window they describe sampling noise inside the window only, and there is no multiple-comparison adjustment.
4. **Is one-month skill meaningful?** Partly. Every model beats climatology at 1 month (0.28-0.39 in 2015-16; 0.50-0.55 in 1997-98), but persistence matches the best models in 1997-98 and the neutral window gives 0.23-0.31. SPI-3 windows share two of three months at t+1, so overlap contributes.
5. **Why does ONI hurt LightGBM in 2015-16 but help in 1997-98?** The trained +ONI runs alarm widely (3-month false-alarm rate 0.74-0.80 in 2015-16, Peirce 0.10-0.16), which pays off only when drought is widespread (drought in 30/187 three-month cases in 2015-16 vs 120/187 in 1997-98). This is a description of two events, not a causal mechanism.
6. **Is the ONI comparison fair across models?** No for TimesFM: its last known ONI is carried forward because its covariate path needs future covariates. Chronos-2 and Timestral take ONI as a native past covariate.
7. **Was there leakage?** Controls: SPI reference ends before each window; inputs end at t and ONI at t-1; ML refit once per event on pre-window targets; settings fixed before test scores; live forecast hashed and released before outcomes. Disclosed: the 1997-98 window was added after the 2015-16 and neutral scores were seen (no setting changed), and the first 2015-16 scores used 11 of 17 regions before the 17-region reruns (re-run on the same 11 regions reproduced the quantiles).
8. **Why is BARMM ranked first for exposure?** Index = headline P (0.69) x rainfed palay share (72%) = 0.498, against 0.187 for the next two. R12 has the highest P (0.70) but a 17% rainfed share. This is an association-based prioritisation; each region is only 1-3 ERA5 points, not rice-area averages.
9. **Can this be used as a warning?** No. It is research on early-warning skill; PAGASA is the authority. At 3 months no model beat climatology in 2015-16, so the January 2027 column should be read against climatology.
10. **Why no fine-tuning, CHIRPS or PAGASA outlook comparison?** Out of scope for the Dec 2 pilot (CLAUDE.md section 4): compute, tiny validation data, and it removes the "off-the-shelf" premise. Listed as next steps.
11. **Is the live forecast scored?** Not yet; scoring starts as ERA5 months arrive (about mid-2027). The frozen file is never modified.

## 3. Repository source manifest (by slide)

| Slide | Files used |
|---|---|
| 1 | CLAUDE.md (scope and claims, sections 1 and 3); paper/main.tex (title, author) |
| 2 | results/data_check.txt (section 3: 15/17, 17/17, 14/17 regions with SPI-3 <= -1); paper/main.tex (Introduction; PAGASA citation) |
| 3 | results/data_check.txt (coverage, ONI range and latest value); paper/main.tex (Sections II-III, SPI definition); src/spi.py |
| 4 | paper/main.tex (Section III: windows, leakage controls); results/data_check.txt (reference periods); results/LIVE_MANIFEST.json (live reference 1996-01 to 2025-12); src/folds.py |
| 5 | paper/main.tex (Table I and Section II-B); config/experiment.yaml; results/env_chronos.txt, env_timesfm.txt |
| 6 | paper/main.tex (Section II-C); src/score.py; results/scores/bootstrap_*_block3.csv |
| 7 | paper/tab_skill.tex; results/scores/headline.csv; paper/numbers.txt; paper/figures/fig_skill_horizon.pdf (re-rendered to PNG at 220 dpi) |
| 8 | paper/tab_oni.tex; paper/tab_detect.tex; paper/numbers.txt (Spearman, regions > 0); paper/figures/fig_region_heatmap.pdf |
| 9 | paper/tab_live.tex; paper/tab_exposure.tex; results/live_forecast_2026-10.csv; results/LIVE_MANIFEST.json; paper/main.tex (live-forecast section) |
| 10 | paper/main.tex (Limitations, Conclusion); CLAUDE.md sections 3, 4, 13 |
| 11 | paper/main.tex (bibliography); GitHub release live-forecast-2026-10 |

Verification performed in this session: every figure number on slides 3-10 was compared by reading against paper/tab_skill.tex, tab_oni.tex, tab_detect.tex, tab_live.tex, tab_exposure.tex, paper/numbers.txt and results/data_check.txt. The three slide figures were re-rendered from the current paper/figures PDFs (regenerated 2026-11-30 15:46) because the older PNGs in slides/img (02:18) predate them. The score CSVs were not independently recomputed; the paper tables are the source for the quoted values. Slide 7 uses the figure unchanged (six panels; its line colours look like a colour-blind-friendly palette but this was not tested), and the heatmap uses a diverging blue-red scale.

Known inconsistency found: slides/OUTLINE.md says drought was 16% of cases in 2015-16 and 64% in 1997-98; those are the 3-month counts (30/187, 120/187). The paper's limitations section says 19% and 61% (1-month counts, 36/187 and 115/187). The Canva deck quotes per-horizon counts only in the speaker answer above, not on a slide.

## 4. External-source manifest

| Use | Creator / organisation | Page | Direct URL | Licence | Accessed |
|---|---|---|---|---|---|
| Slide 2 photo, dry rice field, Camalig, Albay (29 May 2026) | Sen. Kiko Pangilinan (official Facebook post, uploaded to Commons) | https://commons.wikimedia.org/wiki/File:Senator_Kiko_Pangilinan_inspects_the_dry_rice_fields_in_Camalig_caused_by_the_effects_of_climate_change.jpg | https://upload.wikimedia.org/wikipedia/commons/d/d3/Senator_Kiko_Pangilinan_inspects_the_dry_rice_fields_in_Camalig_caused_by_the_effects_of_climate_change.jpg | Public domain, tagged PD-PhilippinesGov on Wikimedia Commons (verify: relies on the Commons tag, not a statement from the Senate) | 2026-11-30 |
| Slide 2 image, Pacific sea-level anomaly, 6 Oct 1997 panel | NASA / JPL-Caltech, PIA26099 | https://commons.wikimedia.org/wiki/File:Comparing_Sea_Level_During_El_Ni%C3%B1o_Events_(PIA26099).jpg | https://upload.wikimedia.org/wikipedia/commons/1/16/Comparing_Sea_Level_During_El_Ni%C3%B1o_Events_%28PIA26099%29.jpg | Public domain (NASA) | 2026-11-30 |
| Slide 2 text and notes, PAGASA statement, 4 Nov 2026 | DOST-PAGASA | https://pagasa.dost.gov.ph/press-release/233 | n/a | Cited from paper/main.tex; not re-opened in this session (verify) | not accessed |

Both images were fetched through the Wikimedia Commons API and viewed locally before use; the Camalig photo shows a dried rice paddy and the NASA image is the October 1997 panel of the El Niño comparison, matching their captions. The NASA image uses a rainbow colour scale from the source and was not altered. No AI-generated images and no external charts were used.

Searches that did not yield a usable image: no PAGASA, WMO, Copernicus or NOAA image was used because licence terms and the exact image page could not be checked in the time available. The NOAA Climate.gov ENSO page was opened for context only.

## 5. Exports

PPTX and PDF were exported from Canva (download links are temporary, about 8 hours). Re-export from the Canva editor if the links have expired.
