"""Detection/calibration table and regional figure over ALL six windows (1997-98, 2009-10, 2015-16, 2018-19, 2023-24, recent).
Reads results/scores_events/{headline,by_region}.csv and results/scores_extra_events/calibration_summary_six_windows.csv.
Writes paper/tab_disc_c.tex, paper/figures/fig_region_compact.pdf, paper/disc_numbers.txt."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from itertools import combinations

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
head = pd.read_csv(ROOT / "results/scores_events/headline.csv")
reg = pd.read_csv(ROOT / "results/scores_events/by_region.csv")
cal = pd.read_csv(ROOT / "results/scores_extra_events/calibration_summary_six_windows.csv")
WIN = ["E1997", "E2009", "E2015", "E2018", "E2023", "RECENT"]
LAB = ["1997--98", "2009--10", "2015--16", "2018--19", "2023--24", "Recent"]
NAMES = {"persistence": "Persistence", "lightgbm": "LightGBM", "random_forest": "Random forest", "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5", "timestral": "Timestral"}
ROWS = [("persistence", "none")] + [(m, r) for m in ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"] for r in ["none", "oni"]]
RUN = {"none": "SPI", "oni": "+ONI"}


def f(x, d=2):
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace("-", "$-$") if s.startswith("-") else s


def shade(v, txt, sat):
    t = min(abs(v) / sat, 1.0)
    base = (0.33, 0.58, 0.85) if v >= 0 else (0.90, 0.38, 0.32)
    r, g, b = [1 - t * (1 - c) for c in base]
    return rf"\cellcolor[rgb]{{{r:.3f},{g:.3f},{b:.3f}}}{txt}"


def get(df, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    return q.iloc[0]


body, nums = [], []
for m, run in ROWS:
    cells = []
    for w in WIN:
        a = get(head, event=w, horizon=3, model=m, run=run).auc
        cells.append(shade(a - 0.5, f(a), 0.3))
    for w in WIN:
        b = get(cal, event=w, horizon=3, model=m, run=run).brier_skill
        cells.append(shade(b, f(b), 1.0))
    body.append(f"{NAMES[m]} & {RUN[run]} & " + " & ".join(cells) + r" \\ \hline")
cl = [f(get(head, event=w, horizon=3, model="climatology", run="none").auc) for w in WIN]
body.append("Climatology & -- & " + " & ".join(cl) + r" & \multicolumn{6}{c|}{0 by definition} \\ \hline")
note = (r"AUC: how well a model ranks dry cases above non-dry cases (0.5 is guessing, 1 is perfect). BSS: accuracy of the drought probabilities relative to climatology (0 is no gain, negative is worse). "
        r"Both are for 3-month forecasts of SPI-3 $\le -1$; AUC is coloured by distance from 0.5. Drought occurred in " + ", ".join(
            f"{100*get(cal, event=w, horizon=3, model='climatology', run='none').obs_freq:.0f}\\%" for w in WIN) + r" of cases in the six windows.")
tex = "\n".join([r"\begin{table*}[t]", r"\caption{Can the Models Spot Drought at 3 Months? (Blue Is Better, Red Is Worse)}", r"\label{tab:disc}", r"\centering\small",
                 r"\renewcommand{\arraystretch}{1.08}", r"\begin{adjustbox}{max width=\textwidth}", r"\begin{tabular}{|l|l|cccccc|cccccc|}", r"\hline",
                 r" & & \multicolumn{6}{c|}{AUC} & \multicolumn{6}{c|}{Brier skill score (BSS)} \\ \hline",
                 r"\textbf{Model} & \textbf{Run} & " + " & ".join(LAB) + " & " + " & ".join(LAB) + r" \\ \hline"] + body
                + [r"\end{tabular}\end{adjustbox}", r"\par\smallskip{\footnotesize " + note + "}", r"\end{table*}"])
(P / "tab_disc_c.tex").write_text(tex + "\n")

# numbers for the text
for h in [1, 3]:
    for run in ["none", "oni"]:
        for grp, ms in [("trees", ["lightgbm", "random_forest"]), ("fm", ["chronos2", "timesfm", "timestral"])]:
            a = [get(head, event=w, horizon=h, model=m, run=run).auc for w in WIN for m in ms]
            p = [get(head, event=w, horizon=h, model=m, run=run).peirce for w in WIN for m in ms]
            hit = [get(head, event=w, horizon=h, model=m, run=run).hit_rate for w in WIN for m in ms]
            fa = [get(head, event=w, horizon=h, model=m, run=run).false_alarm_rate for w in WIN for m in ms]
            nums.append(f"h{h} {grp}/{run}: AUC {min(a):.2f}..{max(a):.2f}; Peirce {min(p):.2f}..{max(p):.2f}; hit {min(hit):.2f}..{max(hit):.2f}; FA {min(fa):.2f}..{max(fa):.2f}")
for h in [1, 2, 3]:
    ac = [get(head, event=w, horizon=h, model="climatology", run="none").auc for w in WIN]
    nums.append(f"h{h} climatology AUC {min(ac):.2f}..{max(ac):.2f}")
for m in ["lightgbm", "random_forest"]:
    mp = [get(cal, event=w, horizon=3, model=m, run="oni").mean_p for w in WIN]
    bs = [get(cal, event=w, horizon=3, model=m, run="oni").brier_skill for w in WIN]
    nums.append(f"{m}+ONI h3 mean P by window: " + ", ".join(f"{x:.2f}" for x in mp) + "; BSS: " + ", ".join(f"{x:.2f}" for x in bs))
nums.append("obs freq by window (h3): " + ", ".join(f"{get(cal, event=w, horizon=3, model='climatology', run='none').obs_freq:.2f}" for w in WIN))
# SPI-only models: windows with AUC>0.5 at h3
for m in ["lightgbm", "chronos2", "timesfm", "timestral", "random_forest"]:
    a = [get(head, event=w, horizon=3, model=m, run="none").auc for w in WIN]
    nums.append(f"{m} none h3 AUC: " + ", ".join(f"{x:.2f}" for x in a))
(P / "disc_numbers.txt").write_text("\n".join(nums) + "\n")
print("\n".join(nums))

S5 = ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
d = reg[(reg.run == "none") & reg.model.isin(S5) & reg.event.isin(WIN)]
g = d.groupby(["event", "region", "horizon"]).crps_skill.mean().unstack(["event", "horizon"])
order = ["NCR", "CAR", "R01", "R02", "R03", "R4A", "MIMAROPA", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "BARMM"]
share = pd.read_csv(ROOT / "data/processed/psa_region_rainfed_share.csv").set_index("region")["rainfed_share"]
plt.rcParams.update({"font.size": 7, "font.family": "serif"})
fig, ax = plt.subplots(1, 3, figsize=(7.2, 3.3), gridspec_kw={"width_ratios": [1, 1, 0.55]}, sharey=True)
short = ["97–98", "09–10", "15–16", "18–19", "23–24", "Rec."]
for a, h, t in [(ax[0], 1, "(a) 1 month"), (ax[1], 3, "(b) 3 months")]:
    M = np.column_stack([g[(w, h)].reindex(order).values for w in WIN])
    im = a.imshow(M, cmap="RdBu", vmin=-0.6, vmax=0.6, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            a.text(j, i, f"{M[i, j]:.2f}".replace("-", "−"), ha="center", va="center", fontsize=4.6)
    a.set_xticks(range(6)); a.set_xticklabels(short, fontsize=6)
    a.set_yticks(range(len(order))); a.set_yticklabels(order)
    a.set_title(t, fontsize=8)
fig.colorbar(im, ax=ax[:2], orientation="horizontal", label="CRPS skill vs climatology (mean of five SPI-only models)", fraction=0.04, pad=0.12, aspect=40)
s = share.reindex(order) * 100
ax[2].barh(range(len(order)), s.fillna(0), color="#56B4E9")
for i, v in enumerate(s):
    ax[2].text((0 if np.isnan(v) else v) + 1.5, i, "n/a" if np.isnan(v) else f"{v:.0f}", va="center", fontsize=5.5)
ax[2].set_title("(c) Rainfed share (%)", fontsize=8); ax[2].set_xlim(0, 90)
ax[2].spines[["top", "right"]].set_visible(False)
fig.savefig(P / "figures/fig_region_compact.pdf", bbox_inches="tight")
for h in [1, 2, 3]:
    gg = d[d.horizon == h].groupby(["event", "region"]).crps_skill.mean().unstack("event")
    ev5 = ["E1997", "E2009", "E2015", "E2018", "E2023"]
    rho = [spearmanr(gg[a], gg[b])[0] for a, b in combinations(ev5, 2)]
    n_pos = {w: int((gg[w] > 0).sum()) for w in WIN}
    print(f"h{h}: mean pairwise Spearman (5 El Nino windows) {np.mean(rho):.2f} [{min(rho):.2f},{max(rho):.2f}]; regions>0 per window {n_pos}")
