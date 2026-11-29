"""Build paper figures and LaTeX tables from the real result files. Re-run after any new scoring run.

    .venv/bin/python paper/make_paper_assets.py

Reads : results/scores/headline.csv, results/scores/by_region.csv,
        data/processed/psa_region_rainfed_share.csv, config/regions.yaml
Writes: paper/figures/*.pdf, paper/tab_skill.tex, tab_detect.tex, tab_regions.tex, paper/numbers.txt (values quoted in the text)
Nothing here invents a number: every cell comes from a file above.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
(P / "figures").mkdir(exist_ok=True)

head = pd.read_csv(ROOT / "results/scores/headline.csv")
reg = pd.read_csv(ROOT / "results/scores/by_region.csv")
share = pd.read_csv(ROOT / "data/processed/psa_region_rainfed_share.csv").set_index("region")["rainfed_share"]
regions = yaml.safe_load((ROOT / "config/regions.yaml").read_text())["regions"]

NAMES = {"climatology": "Climatology", "persistence": "Persistence", "lightgbm": "LightGBM",
         "random_forest": "Random forest", "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5",
         "timestral": "Timestral"}
ORDER = ["persistence", "lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
COL = {"persistence": "#7f7f7f", "lightgbm": "#0072B2", "random_forest": "#56B4E9",
       "chronos2": "#D55E00", "timesfm": "#009E73", "timestral": "#CC79A7"}
EV = {"E2015": "2015--16 El Niño", "NEUTRAL": "Neutral 2012--13"}
n_reg = reg["region"].nunique()

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "serif"})

# ---------- Fig 1: CRPS skill vs horizon ----------
fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.4), sharex=True, sharey=True)
for i, ev in enumerate(["E2015", "NEUTRAL"]):
    for j, run in enumerate(["none", "oni"]):
        ax = axes[i, j]
        for m in ORDER:
            if m == "persistence" and run == "oni":
                continue
            d = head[(head.event == ev) & (head.model == m) & (head.run == run)].sort_values("horizon")
            ax.plot(d["horizon"], d["crps_skill"], marker="o", ms=3.5, lw=1.4, color=COL[m],
                    label=NAMES[m])
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks([1, 2, 3])
        ax.set_title(f"{EV[ev].replace('--', '–')}, " + ("SPI only" if run == "none" else "SPI + ONI"), fontsize=8)
        if j == 0:
            ax.set_ylabel("CRPS skill vs climatology")
        if i == 1:
            ax.set_xlabel("Horizon (months)")
axes[0, 0].legend(fontsize=6.5, frameon=False, ncol=2, loc="lower left")
fig.tight_layout()
fig.savefig(P / "figures/fig_skill_horizon.pdf")
plt.close(fig)

# ---------- Fig 2: region heat map, E2015 ----------
fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
order_regions = sorted(reg["region"].unique())
for ax, h in zip(axes, [1, 2, 3]):
    d = reg[(reg.event == "E2015") & (reg.horizon == h) & (reg.run == "none") & reg.model.isin(ORDER[1:])]
    piv = d.pivot(index="region", columns="model", values="crps_skill").reindex(index=order_regions, columns=ORDER[1:])
    im = ax.imshow(piv.values, cmap="RdBu", vmin=-0.6, vmax=0.6, aspect="auto")
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels([NAMES[c] for c in piv.columns], rotation=60, ha="right", fontsize=6.5)
    ax.set_title(f"{h}-month horizon", fontsize=8)
    for (r, c), v in np.ndenumerate(piv.values):
        ax.text(c, r, f"{v:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5.5)
axes[0].set_yticks(range(len(order_regions)))
axes[0].set_yticklabels(order_regions, fontsize=7)
fig.colorbar(im, ax=axes, shrink=0.8, label="CRPS skill vs climatology")
fig.savefig(P / "figures/fig_region_heatmap.pdf", bbox_inches="tight")
plt.close(fig)


# ---------- tables ----------
def fmt(v, d=2):
    if pd.isna(v):
        return "--"
    if round(v, d) == 0:
        v = 0.0                                  # avoid "-0.00"
    return f"{v:.{d}f}".replace("-", "$-$")


rows = []
rows.append(r"\begin{table}[t]")
rows.append(r"\caption{CRPS Skill Relative to Climatology (Positive Means Better)}")
rows.append(r"\label{tab:skill}")
rows.append(r"\centering\small")
rows.append(r"\renewcommand{\arraystretch}{1.1}")
rows.append(r"\begin{tabular}{|l|l|ccc|ccc|}")
rows.append(r"\hline")
rows.append(r" & & \multicolumn{3}{c|}{2015--16 El Ni\~no} & \multicolumn{3}{c|}{Neutral 2012--13} \\ \hline")
rows.append(r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo \\ \hline")
for m in ORDER:
    for run, rn in [("none", "SPI"), ("oni", "+ONI")]:
        d = head[(head.model == m) & (head.run == run)]
        if d.empty:
            continue
        cells = []
        for ev in ["E2015", "NEUTRAL"]:
            for h in [1, 2, 3]:
                v = d[(d.event == ev) & (d.horizon == h)]["crps_skill"]
                cells.append(fmt(v.iloc[0]) if len(v) else "--")
        rows.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
rows.append(r"\end{tabular}")
rows.append(r"\end{table}")
rows.append("")

# detection table (E2015)
rows.append(r"\begin{table}[t]")
rows.append(r"\caption{Drought Detection in the 2015--16 Event (SPI $\le -1$, Alarm at $P\ge 0.5$)}")
rows.append(r"\label{tab:detect}")
rows.append(r"\centering\small")
rows.append(r"\renewcommand{\arraystretch}{1.1}")
rows.append(r"\begin{tabular}{|l|l|ccc|ccc|}")
rows.append(r"\hline")
rows.append(r" & & \multicolumn{3}{c|}{1 month} & \multicolumn{3}{c|}{2 months} \\ \hline")
rows.append(r"\textbf{Model} & \textbf{Run} & Hit & FA & Peirce & Hit & FA & Peirce \\ \hline")
for m in ORDER:
    for run, rn in [("none", "SPI"), ("oni", "+ONI")]:
        d = head[(head.model == m) & (head.run == run) & (head.event == "E2015")]
        if d.empty:
            continue
        cells = []
        for h in [1, 2]:
            r = d[d.horizon == h].iloc[0]
            cells += [fmt(r.hit_rate), fmt(r.false_alarm_rate), fmt(r.peirce)]
        rows.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
n1 = head[(head.event == "E2015") & (head.horizon == 1)]["n_events"].iloc[0]
n2 = head[(head.event == "E2015") & (head.horizon == 2)]["n_events"].iloc[0]
rows.append(r"\end{tabular}")
rows.append(r"\par\smallskip{\footnotesize Hit = hit rate, FA = false alarm rate. Observed droughts: "
            f"{int(n1)} at 1 month, {int(n2)} at 2 months (of {int(head[(head.event=='E2015')&(head.horizon==1)]['n'].iloc[0])} forecasts)."
            r"}")
rows.append(r"\end{table}")
rows.append("")

# region points table
rows.append(r"\begin{table}[t]")
rows.append(r"\caption{Sample Points per Region and Rainfed Share of Palay Production (2021--2025 Mean)}")
rows.append(r"\label{tab:regions}")
rows.append(r"\centering\small")
rows.append(r"\renewcommand{\arraystretch}{1.05}")
rows.append(r"\begin{tabular}{|l|c|c|c|}")
rows.append(r"\hline")
rows.append(r"\textbf{Region} & \textbf{Points} & \textbf{Rainfed share} & \textbf{In results} \\ \hline")
in_res = set(reg["region"].unique())
for code, info in regions.items():
    s = f"{100*share[code]:.1f}\\%" if code in share.index else "n/a"
    rows.append(f"{code} & {len(info['points'])} & {s} & " + ("yes" if code in in_res else "pending") + r" \\ \hline")
rows.append(r"\end{tabular}")
rows.append(r"\end{table}")
text = "\n".join(rows)
# scale the 8-column tables to the column width
text = text.replace("\\begin{tabular}{|l|l|ccc|ccc|}", "\\resizebox{\\columnwidth}{!}{%\n\\begin{tabular}{|l|l|ccc|ccc|}")
text = text.replace("\\end{tabular}\n\\end{table}", "\\end{tabular}}\n\\end{table}")
text = text.replace("\\end{tabular}\n\\par", "\\end{tabular}}\n\\par")
parts = [x.strip() + "\n\\end{table}\n" for x in text.split("\\end{table}") if x.strip()]
parts[2] = parts[2].replace("\\end{tabular}}", "\\end{tabular}")   # regions table is not scaled
for name, body in zip(["tab_skill", "tab_detect", "tab_regions"], parts):
    (P / f"{name}.tex").write_text(body)

# ---------- numbers quoted in text ----------
out = [f"regions in results: {n_reg} {sorted(in_res)}"]
for ev in ["E2015", "NEUTRAL"]:
    for h in [1, 2, 3]:
        d = head[(head.event == ev) & (head.horizon == h) & (head.run == "none")]
        uni = d[d.model.isin(["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"])]
        out.append(f"{ev} h{h}: n_events={int(d.n_events.iloc[0])}  univariate model skill range "
                   f"{uni.crps_skill.min():.2f}..{uni.crps_skill.max():.2f}; persistence {d[d.model=='persistence'].crps_skill.iloc[0]:.2f}; "
                   f"clim crps {d[d.model=='climatology'].crps.iloc[0]:.3f}")
(P / "numbers.txt").write_text("\n".join(out))
print("\n".join(out))
