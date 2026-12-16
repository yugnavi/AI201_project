"""Compact versions of the paper's result tables, built from the same score files as make_paper_assets.py.

    .venv/bin/python paper/make_compact_tables.py

Note: tab_skill_c.tex and tab_oni_c.tex are overwritten by extra/make_final_tables.py (the multi-event
versions). Re-run that script after this one.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
X = ROOT / "results" / "scores_extra"
head = pd.concat([pd.read_csv(ROOT / "results/scores/headline.csv"),
                  pd.read_csv(ROOT / "results/scores_E1997/headline.csv")], ignore_index=True)
pooled = pd.read_csv(X / "pooled_skill_E2015_E1997.csv")
cal = pd.read_csv(X / "calibration_summary_E2015_E1997.csv")
boot = pd.concat([pd.read_csv(ROOT / f"results/scores/bootstrap_{ev}_block3.csv") for ev in ["E2015", "E1997"]],
                 ignore_index=True)
NAMES = {"persistence": "Persistence", "lightgbm": "LightGBM", "random_forest": "Random forest",
         "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5", "timestral": "Timestral"}
MR = [(m, run, rn) for m in NAMES for run, rn in [("none", "SPI"), ("oni", "+ONI")]
      if not (m == "persistence" and run == "oni")]


def f(x, d=2):
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace("-", "$-$") if s.startswith("-") else s


def shade(v, txt, sat=0.6):
    """Colour a skill cell: blue = better than climatology, red = worse, white = 0 (saturates at +/-0.6)."""
    t = min(abs(v) / sat, 1.0)
    base = (0.33, 0.58, 0.85) if v >= 0 else (0.90, 0.38, 0.32)
    r, g, b = [1 - t * (1 - c) for c in base]
    return rf"\cellcolor[rgb]{{{r:.3f},{g:.3f},{b:.3f}}}{txt}"


def table(name, caption, label, colspec, header, body, note, wide):
    env = "table*" if wide else "table"
    w = r"\textwidth" if wide else r"\columnwidth"
    t = [rf"\begin{{{env}}}[t]", rf"\caption{{{caption}}}", rf"\label{{{label}}}", r"\centering\small",
         r"\renewcommand{\arraystretch}{1.08}", rf"\begin{{adjustbox}}{{max width={w}}}",
         rf"\begin{{tabular}}{{{colspec}}}", r"\hline"] + header + body + [r"\end{tabular}\end{adjustbox}",
         r"\par\smallskip{\footnotesize " + note + "}", rf"\end{{{env}}}"]
    (P / f"{name}.tex").write_text("\n".join(t) + "\n")


nr = []
for h in [1, 2, 3]:
    v = head[(head.event == "NEUTRAL") & (head.horizon == h) & (head.run == "none") & head.model.isin(["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"])]["crps_skill"]
    nr.append(f"{f(v.min())} to {f(v.max())} at {h} month" + ("s" if h > 1 else ""))
nr = ", ".join(nr)
rows_v = []
for m, run, rn in MR:
    vals = []
    for ev in ["E2015", "E1997"]:
        for h in [1, 2, 3]:
            vals.append((head[(head.event == ev) & (head.horizon == h) & (head.model == m) & (head.run == run)]["crps_skill"].iloc[0], ""))
    for h in [1, 2, 3]:
        r = pooled[(pooled.group == "POOLED") & (pooled.horizon == h) & (pooled.model == m) & (pooled.run == run)].iloc[0]
        vals.append((r.crps_skill, "$^{*}$" if r.lo > 0 else ""))
    rows_v.append((m, run, rn, vals))
best = [max(r[3][c][0] for r in rows_v) for c in range(9)]
body = []
for m, run, rn, vals in rows_v:
    cells = []
    for c, (v, star) in enumerate(vals):
        t = f(v)
        cells.append(shade(v, t + star))
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
table("tab_skill_c", r"Forecast Skill Compared with Guessing a Normal Year (Blue Is Better, Red Is Worse)", "tab:skill",
      "|l|l|ccc|ccc|ccc|",
      [r" & & \multicolumn{3}{c|}{2015--16} & \multicolumn{3}{c|}{1997--98} & \multicolumn{3}{c|}{Pooled El Ni\~no} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo \\ \hline"],
      body,
      rf"Skill compares each model with simply guessing a normal year. 0 means no better than that guess, 0.30 means about 30\% fewer errors, and a negative value means worse. "
      rf"Each cell covers 187 forecasts. ``Pooled'' combines both El Ni\~no events (1997--98 counts more because its errors were larger). A star ($^{{*}}$) means the gain is very unlikely to be chance. "
      rf"Gains at 1 month are clear in both events; at 2 and 3 months they are clear only in 1997--98 and only for some models, and in 2015--16 not at all. "
      rf"In the neutral year 2012--13, models without ONI scored {nr}.", True)

body = []
for m, run, rn in MR:
    cells = []
    for ev in ["E2015", "E1997"]:
        h = head[(head.event == ev) & (head.horizon == 3) & (head.model == m) & (head.run == run)].iloc[0]
        b = boot[(boot.event == ev) & (boot.horizon == 3) & (boot.model == m) & (boot["run"] == run)].iloc[0]
        c = cal[(cal.event == ev) & (cal.horizon == 3) & (cal.model == m) & (cal["run"] == run)].iloc[0]
        cells += [shade(h.hit_rate - h.false_alarm_rate, f"{h.hit_rate:.2f}/{h.false_alarm_rate:.2f}"), shade(b.auc - 0.5, f(b.auc), 0.3), f(c.mean_p), shade(c.brier_skill, f(c.brier_skill), 1.0)]
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
cl = [f(head[(head.event == ev) & (head.horizon == 3) & (head.model == "climatology")]["auc"].iloc[0]) for ev in ["E2015", "E1997"]]
body.append(f"Climatology & -- & -- & {cl[0]} & -- & -- & -- & {cl[1]} & -- & -- \\\\ \\hline")
of = {ev: cal[(cal.event == ev) & (cal.horizon == 3)]["obs_freq"].iloc[0] for ev in ["E2015", "E1997"]}
table("tab_disc_c", r"Can the Models Spot Drought at 3 Months? (Blue Is Better, Red Is Worse)", "tab:disc",
      "|l|l|cccc|cccc|",
      [r" & & \multicolumn{4}{c|}{2015--16 El Ni\~no} & \multicolumn{4}{c|}{1997--98 El Ni\~no} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & Hit/FA & AUC & Mean $P$ & BSS & Hit/FA & AUC & Mean $P$ & BSS \\ \hline"],
      body,
      rf"Hit/FA: share of real droughts that raised an alarm, and share of non-droughts that raised a false alarm (alarm when the drought probability is at least 0.5); colour shows hit minus false alarm. "
      rf"AUC: how well the model ranks dry cases above non-dry cases (0.5 is guessing, 1 is perfect). Mean $P$: the average drought probability the model gave; drought actually occurred in {100*of['E2015']:.0f}\% of cases in 2015--16 and {100*of['E1997']:.0f}\% in 1997--98 (not coloured). "
      rf"BSS: accuracy of the probabilities relative to climatology (0 is no gain, negative is worse). Climatology never raises an alarm.", True)

psa = pd.read_csv(X / "psa_association.csv").set_index("spec")
yld = pd.read_csv(X / "psa_yield_association.csv").set_index("spec")
both = pd.concat([psa, yld])


def cell(spec, ci=False):
    r = both.loc[spec]
    return f"{f(r.coef, 3)} [{f(r.boot_lo)}, {f(r.boot_hi)}]" if ci else f(r.coef, 3)


rows = [("Production", "PRIMARY: D ~ SPI_lag1, region x quarter FE", "rob: rainfed alone ~ SPI_lag1", "rob: irrigated alone ~ SPI_lag1"),
        ("Yield", "DECOMP: D_yield ~ SPI_lag1", "DECOMP: rainfed yield alone ~ SPI_lag1", "DECOMP: irrigated yield alone ~ SPI_lag1"),
        ("Area harvested", "DECOMP: D_area ~ SPI_lag1", "DECOMP: rainfed area alone ~ SPI_lag1", "DECOMP: irrigated area alone ~ SPI_lag1")]
body = [f"{n} & {cell(a, True)} & {cell(b)} & {cell(c)} \\\\ \\hline" for n, a, b, c in rows]
n_gap = int(both.loc[rows[0][1], "n"])
table("tab_psa_c", r"Response of Palay Production, Yield and Area to the Previous-Quarter SPI-3 (Association Only)", "tab:psa",
      "|l|c|c|c|",
      [r"\textbf{Outcome} & \textbf{Rainfed minus irrigated} & \textbf{Rainfed alone} & \textbf{Irrigated alone} \\ \hline"],
      body,
      rf"Coefficient per unit of SPI-3 on the year-on-year change in log value, with region-by-quarter fixed effects (positive: falls more when dry); "
      rf"brackets are 95\% bootstrap intervals over years; $n={n_gap}$ region-quarters for the gap. Production $\approx$ area $\times$ yield.", False)

oni = pd.read_csv(X / "oni_effect_E2015_E1997.csv")
body = []
for m in ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]:
    cells = []
    for g in ["E2015", "E1997", "POOLED"]:
        r = oni[(oni.group == g) & (oni.horizon == 3) & (oni.model == m)].iloc[0]
        cells.append(shade(r.oni_effect, f(r.oni_effect) if g != "POOLED" else f"{f(r.oni_effect)} [{f(r.lo)}, {f(r.hi)}]"))
    body.append(f"{NAMES[m]} & " + " & ".join(cells) + r" \\ \hline")
table("tab_oni_c", r"Does Adding El Ni\~no Strength (ONI) Help at 3 Months? (Blue Helps, Red Hurts)", "tab:oni",
      "|l|c|c|c|",
      [r"\textbf{Model} & 2015--16 & 1997--98 & Pooled \\ \hline"], body,
      r"Each value is the model's skill with ONI minus its skill without ONI (0 = no change, positive = ONI helps, negative = ONI hurts). Pooled combines both events; brackets show the range that likely contains the true effect (95\% interval), and an interval that includes 0 means the effect could be chance. TimesFM receives ONI in a simpler way than the other two foundation models.", False)
