"""Compact regional figure: mean CRPS skill of the five SPI-only models by region, horizon and event, with rainfed share.

    .venv/bin/python paper/make_region_figure.py
Reads results/scores/by_region.csv, results/scores_E1997/by_region.csv, data/processed/psa_region_rainfed_share.csv
Writes paper/figures/fig_region_compact.pdf. Prints the Spearman check quoted in the text (paper/numbers.txt).
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
reg = pd.concat([pd.read_csv(ROOT / "results/scores/by_region.csv"), pd.read_csv(ROOT / "results/scores_E1997/by_region.csv")])
share = pd.read_csv(ROOT / "data/processed/psa_region_rainfed_share.csv").set_index("region")["rainfed_share"]
M = ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
d = reg[(reg.run == "none") & reg.model.isin(M) & reg.event.isin(["E2015", "E1997"])]
g = d.groupby(["event", "region", "horizon"]).crps_skill.mean().unstack("horizon")
order = ["NCR", "CAR", "R01", "R02", "R03", "R4A", "MIMAROPA", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "BARMM"]
lab = {"R01": "R01", "R4A": "R4A"}
plt.rcParams.update({"font.size": 7, "font.family": "serif"})
fig, ax = plt.subplots(1, 3, figsize=(7.2, 3.3), gridspec_kw={"width_ratios": [1, 1, 0.8]}, sharey=True)
for a, ev, t in [(ax[0], "E2015", "(a) 2015–16"), (ax[1], "E1997", "(b) 1997–98")]:
    m = g.loc[ev].loc[order]
    im = a.imshow(m.values, cmap="RdBu", vmin=-0.6, vmax=0.6, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(3):
            a.text(j, i, f"{m.values[i, j]:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5.5)
    a.set_xticks(range(3)); a.set_xticklabels(["1 mo", "2 mo", "3 mo"])
    a.set_yticks(range(len(order))); a.set_yticklabels(order)
    a.set_title(t, fontsize=8)
fig.colorbar(im, ax=ax[:2], orientation="horizontal", label="CRPS skill vs climatology (mean of five SPI-only models)", fraction=0.04, pad=0.12, aspect=40)
s = share.reindex(order) * 100
ax[2].barh(range(len(order)), s.fillna(0), color="#56B4E9")
for i, v in enumerate(s):
    ax[2].text((0 if np.isnan(v) else v) + 1.5, i, "n/a" if np.isnan(v) else f"{v:.0f}", va="center", fontsize=5.5)
ax[2].set_title("(c) Rainfed share (%)", fontsize=8); ax[2].set_xlim(0, 90)
ax[2].spines[["top", "right"]].set_visible(False)
fig.savefig(ROOT / "paper/figures/fig_region_compact.pdf", bbox_inches="tight")
for h in [1, 2, 3]:
    a, b = g.loc["E2015"][h], g.loc["E1997"][h]
    print(f"h{h}: Spearman(E2015,E1997)={spearmanr(a, b)[0]:.2f}; regions>0: {int((a>0).sum())}, {int((b>0).sum())}")
