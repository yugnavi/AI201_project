"""Plot the FROZEN live forecast (read-only on results/live_forecast_2026-10.csv and data/processed).

Usage: .venv/bin/python src/plot_live_forecast.py
Output: results/forecast_plots/*.png  (new folder; the frozen files are never written)

Observed SPI-3 uses the same reference as the frozen forecast (manifest `spi_reference`).
Forecast is research on early-warning skill, not an official warning.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spi import spi  # noqa: E402

OUT = ROOT / "results" / "forecast_plots"
OUT.mkdir(parents=True, exist_ok=True)
fc = pd.read_csv(ROOT / "results" / "live_forecast_2026-10.csv")
man = json.loads((ROOT / "results" / "LIVE_MANIFEST.json").read_text())
ref_a, ref_b = [x.strip() for x in man["spi_reference"].split("..")]
mon = pd.read_csv(ROOT / "data" / "processed" / "region_monthly.csv")
obs = pd.DataFrame({r: spi(g.set_index("month").precip_mm, 3, ref_a, ref_b) for r, g in mon.groupby("region")})
obs = obs.loc[:"2026-10"]
fc["t"] = pd.PeriodIndex(fc.target_month, freq="M")
regions = sorted(fc.region.unique())
TARGETS = ["Nov 2026", "Dec 2026", "Jan 2027"]

# palette (reference instance, light mode) in fixed order; climatology is the neutral reference
INK, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
COL = {"chronos2": "#2a78d6", "timesfm": "#eb6834", "timestral": "#1baf7a", "lightgbm": "#eda100",
       "random_forest": "#e87ba4", "persistence": "#008300", "climatology": "#8a8985"}
MARK = {"chronos2": "o", "timesfm": "s", "timestral": "^", "lightgbm": "D", "random_forest": "v", "persistence": "P", "climatology": "x"}
NAME = {"chronos2": "Chronos-2", "timesfm": "TimesFM 2.5", "timestral": "Timestral", "lightgbm": "LightGBM",
        "random_forest": "Random forest", "persistence": "Persistence", "climatology": "Climatology"}
plt.rcParams.update({"font.size": 9, "axes.facecolor": SURF, "figure.facecolor": SURF, "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": .6})
FOOT = "Frozen live forecast issued from data through 2026-10 (research on early-warning skill; not an official PAGASA warning)."


def save(fig, name, foot_y=-0.06, extra=""):
    fig.text(0.01, foot_y, FOOT + extra, fontsize=7, color=MUTED)
    fig.savefig(OUT / name, dpi=140, bbox_inches="tight")
    plt.close(fig)


# ---- 1. regional-mean median, univariate vs +ONI
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, run, title in zip(axes, ["none", "oni"], ["SPI only", "SPI + ONI"]):
    d = fc[fc.run == run]
    ends = {}
    for m, g in d.groupby("model"):
        y = g.groupby("horizon")["q0.5"].mean().values
        ax.plot(range(3), y, color=COL[m], marker=MARK[m], lw=2, ms=6, label=NAME[m],
                ls="--" if m == "climatology" else "-")
        ends[m] = y[-1]
    # direct labels at right end, de-collided (only where <= 5 series; the legend covers the rest)
    ys = sorted(ends.items(), key=lambda kv: kv[1]) if run == "oni" else []
    placed = []
    for m, y in ys:
        yy = y if not placed or y - placed[-1] > 0.09 else placed[-1] + 0.09
        placed.append(yy)
        ax.annotate(NAME[m], (2, y), xytext=(2.08, yy), va="center", fontsize=8, color=INK,
                    arrowprops=dict(arrowstyle="-", color=GRID, lw=.6))
    ax.axhline(-1, color="#e34948", ls=":", lw=1)
    ax.text(-0.05, -1.03, "drought threshold (SPI-3 = −1)", color="#e34948", fontsize=7.5, va="top")
    ax.set_xticks(range(3)); ax.set_xticklabels(TARGETS); ax.set_xlim(-0.15, 2.7)
    ax.set_title(title, loc="left", fontsize=11)
axes[0].set_ylabel("median SPI-3, mean over 17 regions")
h1, l1 = axes[0].get_legend_handles_labels()
fig.legend(h1, l1, ncol=7, fontsize=8.5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.07))
fig.suptitle("Models agree on a drier-than-normal tilt; ONI makes the ML models much drier", x=0.01, ha="left", fontsize=12)
save(fig, "01_regional_mean_median_by_model.png", foot_y=-0.12)

# ---- 2. P(SPI <= -1): region x model/run heatmaps per horizon
order = [("climatology", "none"), ("persistence", "none"), ("lightgbm", "none"), ("random_forest", "none"),
         ("chronos2", "none"), ("timesfm", "none"), ("timestral", "none"), ("lightgbm", "oni"),
         ("random_forest", "oni"), ("chronos2", "oni"), ("timesfm", "oni"), ("timestral", "oni")]
fig, axes = plt.subplots(1, 3, figsize=(15, 6.2), sharey=True)
for ax, h, tl in zip(axes, [1, 2, 3], TARGETS):
    M = np.array([[fc[(fc.region == r) & (fc.model == m) & (fc.run == u) & (fc.horizon == h)].p_drought.iloc[0]
                   for (m, u) in order] for r in regions])
    im = ax.imshow(M, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.2f}".lstrip("0") if M[i, j] < 1 else "1", ha="center", va="center", fontsize=6.5,
                    color="white" if M[i, j] > .6 else INK)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([f"{NAME[m]}{' +ONI' if u == 'oni' else ''}" for m, u in order], rotation=60, ha="right", fontsize=7.5)
    ax.set_yticks(range(len(regions))); ax.set_yticklabels(regions)
    ax.set_title(f"{tl} (h={h})", loc="left", fontsize=11)
    ax.grid(False)
    ax.axvline(6.5, color=INK, lw=1)
fig.colorbar(im, ax=axes, shrink=0.6, label="P(SPI-3 ≤ −1)")
fig.suptitle("Probability of moderate drought by region and model (left of line: SPI only; right: SPI + ONI)", x=0.01, ha="left", fontsize=12)
save(fig, "02_p_drought_region_model.png", foot_y=-0.2, extra=" P(drought) is read from 9 quantiles, so .05 and .95 are floor/ceiling values.")

# ---- 3. per-region fan charts with recent observed SPI-3
fig, axes = plt.subplots(4, 5, figsize=(16, 12), sharey=True)
fig.subplots_adjust(hspace=0.5, top=0.93)
months_obs = pd.period_range("2025-11", "2026-10", freq="M")
for ax, r in zip(axes.ravel(), regions):
    xo = np.arange(-len(months_obs) + 1, 1)
    ax.plot(xo, obs.loc[months_obs, r].values, color=INK, lw=1.8, label="Observed SPI-3")
    c = fc[(fc.region == r) & (fc.model == "chronos2") & (fc.run == "none")].sort_values("horizon")
    xf = np.arange(1, 4)
    ax.fill_between(xf, c["q0.1"], c["q0.9"], color=COL["chronos2"], alpha=.2, lw=0)
    ax.plot(np.r_[0, xf], np.r_[obs.loc["2026-10", r], c["q0.5"]], color=COL["chronos2"], lw=2, marker="o", ms=4, label="Chronos-2 (80% band)")
    for m, u, key in (("timesfm", "none", "TimesFM"), ("lightgbm", "oni", "LightGBM + ONI")):
        g = fc[(fc.region == r) & (fc.model == m) & (fc.run == u)].sort_values("horizon")
        ax.plot(np.r_[0, xf], np.r_[obs.loc["2026-10", r], g["q0.5"]], color=COL[m], lw=1.8, marker=MARK[m], ms=4, label=key)
    ax.axhline(-1, color="#e34948", ls=":", lw=1)
    ax.axvline(0, color=MUTED, lw=.6)
    ax.set_title(r, loc="left", fontsize=10)
    ax.set_xticks([-11, -6, 0, 3]); ax.set_xticklabels(["Nov 25", "Apr 26", "Oct 26", "Jan 27"], fontsize=7)
    ax.set_ylim(-4.2, 3.2)
for ax in axes.ravel()[len(regions):]:
    ax.axis("off")
h, l = axes[0, 0].get_legend_handles_labels()
lg = axes.ravel()[-1]
lg.legend(h + [plt.Line2D([], [], color="#e34948", ls=":")], l + ["Drought threshold (−1)"], loc="center", fontsize=9, frameon=False)
fig.suptitle("Observed SPI-3 and frozen forecast medians by region (Chronos-2 shown with its 10–90% band)", x=0.01, ha="left", fontsize=13)
fig.supylabel("SPI-3", x=0.005)
save(fig, "03_region_fan_charts.png", foot_y=0.02)

# ---- 4. model spread by region at 3 months: dumbbell min..max across univariate models vs ONI-ML
fig, ax = plt.subplots(figsize=(8.5, 6))
uni = fc[(fc.run == "none") & (fc.horizon == 3) & (fc.model != "climatology")]
oni_ml = fc[(fc.run == "oni") & (fc.horizon == 3) & (fc.model.isin(["lightgbm", "random_forest"]))]
for i, r in enumerate(regions):
    u = uni[uni.region == r]["q0.5"]
    o = oni_ml[oni_ml.region == r]["q0.5"]
    ax.plot([u.min(), u.max()], [i, i], color=COL["chronos2"], lw=6, solid_capstyle="round", alpha=.85)
    ax.plot([o.min(), o.max()], [i + .28, i + .28], color=COL["lightgbm"], lw=6, solid_capstyle="round")
ax.set_yticks(np.arange(len(regions)) + .14); ax.set_yticklabels(regions)
ax.axvline(-1, color="#e34948", ls=":", lw=1); ax.axvline(0, color=MUTED, lw=.6)
ax.invert_yaxis()
ax.set_xlabel("median SPI-3 forecast for Jan 2027")
ax.legend(handles=[plt.Line2D([], [], color=COL["chronos2"], lw=6), plt.Line2D([], [], color=COL["lightgbm"], lw=6)],
          labels=["Univariate models (range of 6)", "LightGBM / random forest + ONI (range)"], frameon=False, loc="lower right", fontsize=8)
ax.set_title("Where the models disagree most at 3 months", loc="left", fontsize=12)
save(fig, "04_jan2027_model_range_by_region.png", foot_y=-0.07)
print("wrote", sorted(p.name for p in OUT.glob("*.png")))
