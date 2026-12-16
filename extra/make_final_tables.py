"""Tables and numbers for the 10-page paper from the multi-event results. Reads results/scores_events (per window),
results/scores_extra_events (pooled bootstrap over five El Nino windows), results/scores_extra/overlap_test.csv.
Writes paper/tab_skill_c.tex, paper/tab_oni_c.tex, paper/extra_numbers.txt. No number is typed by hand."""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
head = pd.read_csv(ROOT / "results/scores_events/headline.csv")
reg = pd.read_csv(ROOT / "results/scores_events/by_region.csv")
tag = "E2015_E1997_E2009_E2018_E2023"
pooled = pd.read_csv(ROOT / f"results/scores_extra_events/pooled_skill_{tag}.csv")
oni = pd.read_csv(ROOT / f"results/scores_extra_events/oni_effect_{tag}.csv")
byreg_oni = pd.read_csv(ROOT / f"results/scores_extra_events/oni_effect_by_region_{tag}.csv")
EV = ["E1997", "E2009", "E2015", "E2018", "E2023"]
WIN = EV + ["RECENT"]
NAMES = {"persistence": "Persistence", "lightgbm": "LightGBM", "random_forest": "Random forest", "chronos2": "Chronos-2",
         "timesfm": "TimesFM 2.5", "timestral": "Timestral", "oni_reg": "ONI regression", "oni_phase": "ONI-phase climatology"}
ROWS = [("persistence", "none"), ("lightgbm", "none"), ("lightgbm", "oni"), ("random_forest", "none"), ("random_forest", "oni"),
        ("chronos2", "none"), ("chronos2", "oni"), ("timesfm", "none"), ("timesfm", "oni"), ("timestral", "none"), ("timestral", "oni"),
        ("oni_reg", "oni"), ("oni_phase", "oni")]
RUN = {"none": "SPI", "oni": "+ONI"}


def f(x, d=2):
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace("-", "$-$") if s.startswith("-") else s


def shade(v, txt, sat=0.6):
    t = min(abs(v) / sat, 1.0)
    base = (0.33, 0.58, 0.85) if v >= 0 else (0.90, 0.38, 0.32)
    r, g, b = [1 - t * (1 - c) for c in base]
    return rf"\cellcolor[rgb]{{{r:.3f},{g:.3f},{b:.3f}}}{txt}"


def get(df, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    return q.iloc[0]


out = []
body = []
for m, run in ROWS:
    cells = []
    for h in [1, 2, 3]:
        r = get(pooled, group="POOLED", horizon=h, model=m, run=run)
        cells.append(shade(r.crps_skill, f(r.crps_skill) + (r"$^{*}$" if r.lo > 0 else "")))
    for w in WIN:
        v = get(head, event=w, horizon=3, model=m, run=run).crps_skill
        cells.append(shade(v, f(v)))
    body.append(f"{NAMES[m]} & {RUN[run]} & " + " & ".join(cells) + r" \\ \hline")
note = (r"Skill compares each model with simply guessing a normal year: 0 means no better than that guess, 0.30 means about 30\% fewer errors, "
        r"negative means worse. Left: skill pooled over the five El Ni\~no windows ($^{*}$: the gain is very unlikely to be chance). Right: 3-month skill in each "
        r"window; the last column is a recent window (targets Nov 2025--Oct 2026, after the models were released). 2018--19 was a weak event. "
        r"Each window has 187 forecasts per cell (170 for the recent window).")
tex = "\n".join([r"\begin{table*}[t]", r"\caption{Forecast Skill Compared with Guessing a Normal Year (Blue Is Better, Red Is Worse)}", r"\label{tab:skill}",
                 r"\centering\small", r"\renewcommand{\arraystretch}{1.08}", r"\begin{adjustbox}{max width=\textwidth}",
                 r"\begin{tabular}{|l|l|ccc|cccccc|}", r"\hline",
                 r" & & \multicolumn{3}{c|}{Pooled, 5 El Ni\~no windows} & \multicolumn{6}{c|}{3-month skill by window} \\ \hline",
                 r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1997--98 & 2009--10 & 2015--16 & 2018--19 & 2023--24 & Recent \\ \hline"]
                + body + [r"\end{tabular}\end{adjustbox}", r"\par\smallskip{\footnotesize " + note + "}", r"\end{table*}"])
(P / "tab_skill_c.tex").write_text(tex + "\n")

body = []
for m in ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]:
    cells = []
    for g in EV + ["POOLED"]:
        r = get(oni, group=g, horizon=3, model=m)
        cells.append(shade(r.oni_effect, f(r.oni_effect) + (r"$^{*}$" if (g == "POOLED" and r.lo > 0) else "")))
    body.append(f"{NAMES[m]} & " + " & ".join(cells) + r" \\ \hline")
note = (r"Each value is the model's 3-month skill with ONI minus its skill without ONI (0 = no change, positive = ONI helps, negative = ONI hurts). "
        r"$^{*}$ marks a pooled effect whose 95\% interval is above zero (otherwise it could be chance). TimesFM receives ONI in a simpler way than the other two foundation models.")
tex = "\n".join([r"\begin{table}[t]", r"\caption{Does Adding El Ni\~no Strength (ONI) Help at 3 Months? (Blue Helps, Red Hurts)}", r"\label{tab:oni}",
                 r"\centering\small", r"\renewcommand{\arraystretch}{1.08}", r"\begin{adjustbox}{max width=\columnwidth}",
                 r"\begin{tabular}{|l|c|c|c|c|c|c|}", r"\hline",
                 r"\textbf{Model} & 97--98 & 09--10 & 15--16 & 18--19 & 23--24 & Pooled \\ \hline"] + body
                + [r"\end{tabular}\end{adjustbox}", r"\par\smallskip{\footnotesize " + note + "}", r"\end{table}"])
(P / "tab_oni_c.tex").write_text(tex + "\n")

S5 = ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
o = []
for h in [1, 2, 3]:
    v = [get(pooled, group="POOLED", horizon=h, model=m, run="none").crps_skill for m in S5]
    o.append(f"pooled5 SPI-only h{h}: {min(v):.2f} to {max(v):.2f}; persistence {get(pooled, group='POOLED', horizon=h, model='persistence', run='none').crps_skill:.2f}")
    for m, run in [(m, r) for m in S5 for r in ["none", "oni"]] + [("oni_reg", "oni"), ("oni_phase", "oni")]:
        r = get(pooled, group="POOLED", horizon=h, model=m, run=run)
        o.append(f"  pooled5 h{h} {m}/{run}: {r.crps_skill:.2f} [{r.lo:.2f}, {r.hi:.2f}]")
for h in [1, 3]:
    for run in ["none"]:
        vals = {w: [get(head, event=w, horizon=h, model=m, run=run).crps_skill for m in S5] for w in WIN}
        o.append(f"h{h} SPI-only five models range by window: " + "; ".join(f"{w} {min(v):.2f}..{max(v):.2f}" for w, v in vals.items()))
        o.append(f"h{h} persistence by window: " + "; ".join(f"{w} {get(head, event=w, horizon=h, model='persistence', run='none').crps_skill:.2f}" for w in WIN))
# sign counts at 3 months, SPI-only, over the 6 windows
for m in S5:
    for run in ["none", "oni"]:
        s = [get(head, event=w, horizon=3, model=m, run=run).crps_skill for w in WIN]
        o.append(f"h3 {m}/{run}: windows with skill>0: {sum(x > 0 for x in s)} of {len(s)}; values " + ", ".join(f"{x:.2f}" for x in s))
for m in ["oni_reg", "oni_phase"]:
    s = [get(head, event=w, horizon=3, model=m, run="oni").crps_skill for w in WIN]
    o.append(f"h3 {m}: windows >0: {sum(x > 0 for x in s)} of 6; " + ", ".join(f"{x:.2f}" for x in s))
# leave-one-event-out pooled skill at 3 months (point estimates, from per-window CRPS x n)
for m, run in [(m, r) for m in S5 for r in ["none", "oni"]] + [("oni_reg", "oni")]:
    loeo = []
    for left in EV:
        keep = [e for e in EV if e != left]
        num = sum(get(head, event=e, horizon=3, model=m, run=run).crps * get(head, event=e, horizon=3, model=m, run=run).n for e in keep)
        den = sum(get(head, event=e, horizon=3, model="climatology", run="none").crps * get(head, event=e, horizon=3, model="climatology", run="none").n for e in keep)
        loeo.append(1 - num / den)
    o.append(f"LOEO pooled h3 {m}/{run}: min {min(loeo):.2f} max {max(loeo):.2f}")
# ONI effect counts
for m in S5:
    s = [get(oni, group=g, horizon=3, model=m).oni_effect for g in EV]
    o.append(f"ONI effect h3 {m}: events >0: {sum(x > 0 for x in s)} of 5; " + ", ".join(f"{x:.2f}" for x in s)
             + f"; pooled {get(oni, group='POOLED', horizon=3, model=m).oni_effect:.2f} [{get(oni, group='POOLED', horizon=3, model=m).lo:.2f},{get(oni, group='POOLED', horizon=3, model=m).hi:.2f}]")
    b = byreg_oni[(byreg_oni.horizon == 3) & (byreg_oni.model == m)].iloc[0]
    o.append(f"  regions where ONI helps (pooled5, h3) {m}: {int(b.regions_oni_helps)} of {int(b.regions)}")
# pretraining check: FM minus LightGBM (SPI-only) by window
for h in [1, 2, 3]:
    for fm in ["chronos2", "timesfm", "timestral"]:
        d = {w: get(head, event=w, horizon=h, model=fm, run="none").crps_skill - get(head, event=w, horizon=h, model="lightgbm", run="none").crps_skill for w in WIN}
        old = np.mean([d[w] for w in ["E1997", "E2009", "E2015", "E2018"]])
        o.append(f"FM-LGBM h{h} {fm}: mean over 1997/2009/2015/2018 {old:.3f}; 2023 {d['E2023']:.3f}; RECENT {d['RECENT']:.3f}")
# regional rank instability across five windows
for h in [1, 2, 3]:
    g = reg[(reg.run == "none") & reg.model.isin(S5) & reg.event.isin(EV) & (reg.horizon == h)].groupby(["event", "region"]).crps_skill.mean().unstack("event")
    rho = [spearmanr(g[a], g[b])[0] for a, b in combinations(EV, 2)]
    o.append(f"regional Spearman across window pairs h{h}: mean {np.mean(rho):.2f} min {min(rho):.2f} max {max(rho):.2f}")
# overlap test
ov = pd.read_csv(ROOT / "results/scores_extra/overlap_test.csv")
ov = ov[(ov.run == "none") & ov.model.isin(["persistence", "lightgbm"])]
for (ev, m, h), g in ov.groupby(["event", "model", "horizon"]):
    o.append(f"overlap-shuffled {ev} {m} h{h}: {g.crps_skill.mean():.2f} (sd {g.crps_skill.std():.2f})")
for h in [1, 2, 3]:
    for ev in ["E2015", "NEUTRAL", "E1997"]:
        r = head[(head.event == ev) & (head.horizon == h) & (head.model == "lightgbm") & (head.run == "none")]
        if len(r):
            o.append(f"real {ev} lightgbm h{h}: {r.iloc[0].crps_skill:.2f}")
(P / "extra_numbers.txt").write_text("\n".join(o) + "\n")
print("\n".join(o))
