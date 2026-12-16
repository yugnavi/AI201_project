"""Slide-sized versions of the result figures (larger fonts, no cell numbers in the heat map).

    .venv/bin/python slides/make_slide_figures.py

Reads the same result files as paper/make_paper_assets.py and writes slides/img/slide_*.png.
Plotting only: no paper figures, tables or scores are touched.
"""
import glob
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "slides" / "img"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))

head = pd.concat([pd.read_csv(ROOT / "results/scores/headline.csv"),
                  pd.read_csv(ROOT / "results/scores_E1997/headline.csv")], ignore_index=True)
reg = pd.concat([pd.read_csv(ROOT / "results/scores/by_region.csv"),
                 pd.read_csv(ROOT / "results/scores_E1997/by_region.csv")], ignore_index=True)

NAMES = {"climatology": "Climatology", "persistence": "Persistence", "lightgbm": "LightGBM",
         "random_forest": "Random forest", "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5",
         "timestral": "Timestral"}
ORDER = ["persistence", "lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
COL = {"persistence": "#555555", "lightgbm": "#0072B2", "random_forest": "#56B4E9",
       "chronos2": "#D55E00", "timesfm": "#009E73", "timestral": "#CC79A7"}
EV_SHORT = {"E2015": "2015–16", "E1997": "1997–98", "NEUTRAL": "Neutral\n2012–13"}

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 1.4, "xtick.major.width": 1.4, "ytick.major.width": 1.4})

# CRPS skill vs horizon
fig, axes = plt.subplots(3, 2, figsize=(7.2, 6.0), sharex=True, sharey=True)
for i, ev in enumerate(["E2015", "E1997", "NEUTRAL"]):
    for j, run in enumerate(["none", "oni"]):
        ax = axes[i, j]
        for m in ORDER:
            if m == "persistence" and run == "oni":
                continue
            d = head[(head.event == ev) & (head.model == m) & (head.run == run)].sort_values("horizon")
            ax.plot(d["horizon"], d["crps_skill"], marker="o", ms=7, lw=2.8, color=COL[m], label=NAMES[m])
        ax.axhline(0, color="black", lw=1.6)
        ax.set_xticks([1, 2, 3])
        ax.set_yticks([-0.8, -0.4, 0, 0.4])
        ax.set_ylim(-0.9, 0.7)
        ax.tick_params(labelsize=14)
        if i == 0:
            ax.set_title("SPI only" if run == "none" else "SPI + ONI", fontsize=17, fontweight="bold", pad=8)
        if j == 0:
            ax.set_ylabel(EV_SHORT[ev], fontsize=15, fontweight="bold")
        if i == 2:
            ax.set_xlabel("Horizon (months)", fontsize=15)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=13, frameon=False, handlelength=1.6, columnspacing=1.2)
fig.tight_layout(rect=(0, 0.1, 1, 1))
fig.savefig(OUT / "slide_skill_horizon.png", dpi=200)
plt.close(fig)

# Region heat map, 3-month horizon, SPI only
order_regions = sorted(reg["region"].unique())
SHORT = {"lightgbm": "LightGBM", "random_forest": "RF", "chronos2": "Chronos-2", "timesfm": "TimesFM",
         "timestral": "Timestral"}
fig, axes = plt.subplots(1, 2, figsize=(6.6, 7.0), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, ev, ttl in zip(axes, ["E2015", "E1997"], ["2015–16", "1997–98"]):
    d = reg[(reg.event == ev) & (reg.horizon == 3) & (reg.run == "none") & reg.model.isin(ORDER[1:])]
    piv = d.pivot(index="region", columns="model", values="crps_skill").reindex(index=order_regions, columns=ORDER[1:])
    im = ax.imshow(piv.values, cmap="RdBu", vmin=-0.6, vmax=0.6, aspect="auto")
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels([SHORT[c] for c in piv.columns], rotation=60, ha="right", fontsize=16)
    ax.set_title(ttl, fontsize=22, fontweight="bold", pad=8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
axes[0].set_yticks(range(len(order_regions)))
axes[0].set_yticklabels(order_regions, fontsize=17)
fig.suptitle("3-month horizon, SPI only", fontsize=18, y=0.995)
cb_ = fig.colorbar(im, ax=axes, shrink=0.75, pad=0.03, ticks=[-0.6, -0.3, 0, 0.3, 0.6])
cb_.set_label("CRPS skill (blue = better)", fontsize=17)
cb_.ax.tick_params(labelsize=15)
fig.savefig(OUT / "slide_region_heatmap.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# Reliability, 1 and 3 months
import calibration as cb  # noqa: E402
fpaths = sorted(glob.glob(str(ROOT / "results/forecasts/*_E2015_*.parquet")) + glob.glob(str(ROOT / "results/forecasts/*_E1997_*.parquet"))
                + [str(ROOT / "results/forecasts/baselines_ml_E2015.parquet"), str(ROOT / "results/forecasts/baselines_ml_E1997.parquet")])
df = cb.load(fpaths)
models = [(m, r) for m in ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"] for r in ("none", "oni")]
fig, axes = plt.subplots(1, 2, figsize=(8.8, 4.6), sharey=True)
for ax, hz in zip(axes, (1, 3)):
    ax.plot([0, 1], [0, 1], color="0.55", lw=1.8, ls="--")
    for m, r in models:
        d = df[(df["model"] == m) & (df["run"] == r) & (df["horizon"] == hz)]
        if d.empty:
            continue
        rel = cb.reliability(d, [])
        rel = rel[rel["n"] >= 10]
        ax.plot(rel["mean_p"], rel["obs_freq"], marker="o", ms=5, lw=2.3, color=COL[m],
                ls="-" if r == "none" else (0, (3, 1.5)),
                label=f"{SHORT[m]} {'+ONI' if r == 'oni' else ''}".strip())
    ax.set_title(f"{hz}-month horizon", fontsize=17, fontweight="bold", pad=6)
    ax.set_xlabel("Forecast P(SPI-3 ≤ −1)", fontsize=15)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([0, 0.5, 1])
    ax.set_yticks([0, 0.5, 1])
    ax.tick_params(labelsize=14)
axes[0].set_ylabel("Observed frequency", fontsize=15)
h, l = axes[1].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, fontsize=11.5, frameon=False, handlelength=1.5, handletextpad=0.4, columnspacing=0.7)
fig.tight_layout(rect=(0, 0.17, 1, 1))
fig.savefig(OUT / "slide_reliability.png", dpi=200)
plt.close(fig)
print("wrote", sorted(p.name for p in OUT.glob("slide_*.png")))

# Key equations
plt.rcParams["mathtext.fontset"] = "cm"
ACC = "#B45309"
blocks = [
    ("1  SPI-3, the drought index",
     [r"$X_t = P_t + P_{t-1} + P_{t-2}$",
      r"$\mathrm{SPI}_t = \Phi^{-1}\!\left[\,q + (1-q)\,G(X_t)\,\right]$"],
     "G: gamma CDF per calendar month, fitted on the\n30 years before each window. q: share of zero sums.\nDrought: SPI-3 ≤ −1."),
    ("2  CRPS from the 9 forecast quantiles",
     [r"$\mathrm{CRPS} \approx \frac{2}{K}\,\Sigma_{k=1}^{K}\;\rho_{\tau_k}\!\left(y-\hat{q}_{\tau_k}\right)$",
      r"$\rho_\tau(u) = u\,\left(\tau-\mathbf{1}\{u<0\}\right)$",
      r"$\tau_k = 0.1, 0.2, \ldots, 0.9 \quad (K = 9)$"],
     None),
    ("3  Skill vs climatology (S > 0 = better)",
     [r"$S = 1 - \mathrm{CRPS}_{\mathrm{model}}\,/\,\mathrm{CRPS}_{\mathrm{clim}}$"],
     None),
    ("4  Drought detection",
     [r"alarm if $\ \hat{P}(\mathrm{SPI}\leq -1)\geq 0.5$",
      r"$\mathrm{PSS} = H - F$"],
     "H: hit rate. F: false-alarm rate (Peirce skill score)."),
    ("5  Exposure, live forecast",
     [r"$E_r = \bar{P}_r \times s_r$"],
     "P̄: mean P(SPI-3 ≤ −1) of LightGBM, Chronos-2 and\nTimesFM (SPI only), Nov–Jan. s: rainfed palay share."),
]
def eq_column(items, path, W=7.3, H=6.5):
    fig = plt.figure(figsize=(W, H))
    y = H - 0.15
    for head_, eqs, note in items:
        fig.text(0.1 / W, y / H, head_, fontsize=21, fontweight="bold", color=ACC, va="top")
        y -= 0.58
        for e in eqs:
            fig.text(0.3 / W, y / H, e, fontsize=26, va="top")
            y -= 0.66
        if note:
            fig.text(0.3 / W, (y + 0.05) / H, note, fontsize=15.5, va="top", color="#333333", linespacing=1.3)
            y -= 0.18 + 0.30 * (note.count("\n") + 1)
        y -= 0.2
    assert y > -0.05, f"{path.name}: overflow by {-y:.2f} in"
    fig.savefig(path, dpi=200, transparent=True)
    plt.close(fig)
    return round(y, 2)


print("left spare in:", eq_column(blocks[:2], OUT / "slide_equations_left.png"))
print("right spare in:", eq_column(blocks[2:], OUT / "slide_equations_right.png"))

# EDA: SPI-3 by region in the two event windows (same SPI as the models)
from matplotlib.patches import FancyBboxPatch  # noqa: E402
import folds as fd  # noqa: E402

plt.rcParams["mathtext.fontset"] = "dejavusans"
monthly = fd.load_monthly()
fig, axes = plt.subplots(1, 2, figsize=(7.4, 7.6), sharey=True, gridspec_kw={"wspace": 0.14})
shares = {}
for ax, ev, ttl in zip(axes, ["E1997", "E2015"], ["1997–98", "2015–16"]):
    e = fd.CFG["events"][ev]
    a, b = pd.Period(e["origin_start"], "M") + 1, pd.Period(e["origin_end"], "M") + 3
    S = pd.DataFrame(fd.event_spi(monthly, ev)).loc[a:b].T.sort_index()
    shares[ev] = float((S.values <= -1).mean())
    im = ax.imshow(S.values, aspect="auto", cmap="BrBG", vmin=-2.5, vmax=2.5)
    cols = list(S.columns)
    idx = [0, 4, 8]
    ax.set_xticks(idx)
    ax.set_xticklabels([c.strftime("%b\n%Y") for c in (cols[i] for i in idx)], fontsize=13)
    ax.set_title(f"{ttl}\n{100 * shares[ev]:.0f}% in drought", fontsize=17, fontweight="bold", pad=8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
axes[0].set_yticks(range(S.shape[0]))
axes[0].set_yticklabels(S.index, fontsize=15)
cb_ = fig.colorbar(im, ax=axes, shrink=0.75, pad=0.03, ticks=[-2, -1, 0, 1, 2])
cb_.set_label("SPI-3 (brown = drier; ≤ −1 = drought)", fontsize=15)
cb_.ax.tick_params(labelsize=14)
fig.savefig(OUT / "slide_eda_spi3.png", dpi=200, bbox_inches="tight", transparent=True)
plt.close(fig)
print("EDA drought share:", {k: round(v, 3) for k, v in shares.items()})


# Pipeline block diagram
def box(ax, x, y, w, h, text, fc, ec, fs=12.5, bold=False, color="black"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012",
                                fc=fc, ec=ec, lw=1.6, transform=ax.transAxes))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, transform=ax.transAxes,
            fontweight="bold" if bold else "normal", color=color, linespacing=1.25)


def arrow(ax, x0, y0, x1, y1, color="#444444"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color=color, lw=2.0, mutation_scale=18))


fig = plt.figure(figsize=(12, 5.6))
ax = fig.add_axes([0, 0, 1, 1])
ax.axis("off")
cols = [
    ("1  Data", [("ERA5 daily rain\n43 points →\n17 regions\n1940 – Oct 2026", "#E8F1FA"),
                 ("NOAA ONI\n(El Niño index)", "#EFE8F7"),
                 ("PSA palay\nirrigated vs\nrainfed", "#EAF5EA")]),
    ("2  Prepare", [("Monthly\nregional rain", "#E8F1FA"),
                    ("SPI-3\ngamma fit on\n30 yrs before\neach window", "#E8F1FA"),
                    ("Rainfed\nshare s", "#EAF5EA")]),
    ("3  Inputs", [("Foundation\nmodels: last\n240 months\nof SPI-3", "#FFF4E0"),
                   ("Trained ML:\nSPI lags 0–11\n+ season", "#FFF4E0"),
                   ("+ONI runs:\nONI up to t−1", "#EFE8F7")]),
    ("4  Models", [("Zero-shot\nChronos-2\nTimesFM 2.5\nTimestral", "#FDE7D6"),
                   ("Trained\nLightGBM\nRandom forest", "#FDE7D6"),
                   ("Baselines\nClimatology\nPersistence", "#F1F1F1")]),
    ("5  Output", [("9 quantiles\n0.1 … 0.9\nper region,\nhorizon 1–3", "#FFFFFF"),
                   ("P(SPI-3 ≤ −1)", "#FFFFFF")]),
    ("6  Evaluate", [("Backtests\n2015–16\n1997–98\nneutral 2012–13\n→ CRPS skill,\nPeirce score", "#E9F3EC"),
                     ("Live forecast\ndata to Oct 2026\nfrozen, SHA-256\n→ E = P × s", "#FBE9DD")]),
]
W, gap, x0, top, bottom = 0.1377, 0.03, 0.012, 0.88, 0.19
for i, (hdr, items) in enumerate(cols):
    x = x0 + i * (W + gap)
    ax.text(x + W / 2, top + 0.055, hdr, ha="center", va="center", fontsize=15, fontweight="bold", color=ACC,
            transform=ax.transAxes)
    n = len(items)
    g = 0.03
    h = (top - bottom - g * (n - 1)) / n
    for k, (t, fc) in enumerate(items):
        y = top - (k + 1) * h - k * g
        box(ax, x, y, W, h, t, fc, "#9A9A9A", fs=12.5)
    if i < len(cols) - 1:
        arrow(ax, x + W + 0.003, (top + bottom) / 2, x + W + gap - 0.003, (top + bottom) / 2)
box(ax, 0.012, 0.015, 0.976, 0.13,
    "Fairness & reproducibility: same SPI, inputs, output format and scoring code for every model\n"
    "settings fixed before any test score  ·  no fine-tuning  ·  pinned model versions",
    "#2B2B2B", "#2B2B2B", fs=13, bold=True, color="white")
fig.savefig(OUT / "slide_pipeline.png", dpi=200, transparent=True)
plt.close(fig)


# Leakage-safe design timeline (example: 2015-16 event)
fig = plt.figure(figsize=(12, 5.4))
ax = fig.add_axes([0.03, 0.47, 0.94, 0.47])
yr = lambda s: int(s[:4]) + (int(s[5:7]) - 1) / 12  # noqa: E731
bars = [("SPI reference: gamma fitted on 1985–2014", 1985.0, 2015.0, "#7FB3D5", 3),
        ("Trained ML: fitted once on all targets up to Jun 2015", 1980.0, yr("2015-07"), "#A9D18E", 2),
        ("Test window: 11 origins, Jul 2015 – May 2016", yr("2015-07"), yr("2016-06"), "#F4A259", 1),
        ("Targets to Aug 2016", yr("2016-06"), yr("2016-09"), "#F8CFA4", 1)]
for lab, a, b, c, row in bars:
    ax.barh(row, b - a, left=a, height=0.62, color=c, edgecolor="#555555")
for lab, a, b, c, row in bars[:3]:
    ax.text(a + 0.3 if row > 1 else a - 0.3, row, lab, va="center", ha="left" if row > 1 else "right", fontsize=14.5)
ax.set_xlim(1980, 2017.5)
ax.set_ylim(0.4, 3.6)
ax.set_yticks([])
ax.set_xticks([1985, 1990, 1995, 2000, 2005, 2010, 2015])
ax.tick_params(labelsize=14)
for s in ["left", "right", "top"]:
    ax.spines[s].set_visible(False)
ax.set_title("Example: the 2015–16 event (each event gets its own reference and its own ML fit)", fontsize=15, loc="left")

ax2 = fig.add_axes([0.03, 0.04, 0.50, 0.30])
ax2.axis("off")
ax2.set_xlim(-4.6, 3.6)
ax2.set_ylim(0, 2.6)
ax2.text(-4.5, 2.6, "One forecast made at origin month t", fontsize=15, fontweight="bold", va="top")
for m in range(-4, 4):
    lab = "t" if m == 0 else f"t{m:+d}".replace("-", "−")
    spi_in = m <= 0
    oni_in = m <= -1
    ax2.add_patch(FancyBboxPatch((m - 0.45, 0.85), 0.9, 0.55, boxstyle="round,pad=0.02",
                                 fc="#A9D18E" if spi_in else "#F4A259", ec="#555555"))
    ax2.text(m, 1.125, lab, ha="center", va="center", fontsize=13)
    ax2.add_patch(FancyBboxPatch((m - 0.45, 0.15), 0.9, 0.5, boxstyle="round,pad=0.02",
                                 fc="#C9B6E4" if oni_in else "#EEEEEE", ec="#999999"))
ax2.text(-4.55, 1.125, "SPI", ha="right", va="center", fontsize=13)
ax2.text(-4.55, 0.4, "ONI", ha="right", va="center", fontsize=13)
ax2.text(2.0, 1.62, "targets t+1 … t+3", ha="center", fontsize=13, color="#B45309", fontweight="bold")
ax2.text(-2.0, 1.62, "inputs", ha="center", fontsize=13, color="#3B7A1E", fontweight="bold")

rules = ["1  SPI reference ends before the window",
         "2  Inputs end at the origin month t",
         "3  ONI only up to t−1 (it needs month t+1)",
         "4  Settings fixed; no tuning on test windows",
         "5  Live forecast frozen before outcomes"]
fig.text(0.575, 0.365, "Leakage safeguards", fontsize=15, fontweight="bold", color=ACC, va="top")
y = 0.30
for r in rules:
    fig.text(0.575, y, r, fontsize=13.5, va="top")
    y -= 0.058
fig.savefig(OUT / "slide_timeline.png", dpi=200, transparent=True)
plt.close(fig)
print("wrote pipeline + timeline")


# Backup: ERA5 pre-1979 rainfall step by region
st = pd.read_csv(ROOT / "results/eda/tables/12_pre_post_1979_step.csv").sort_values("pct_diff")
fig, ax = plt.subplots(figsize=(10, 6.2))
sig = st["welch_p"] < 0.05
ax.barh(st["region"], st["pct_diff"], color=np.where(sig, "#B45309", "#B8B8B8"))
ax.axvline(0, color="black", lw=1.4)
ax.set_xlabel("Mean annual rain, 1979–2008 vs 1950–78 (%)", fontsize=17)
ax.tick_params(labelsize=15)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.text(0.98, 0.04, f"orange: Welch p < 0.05 ({int(sig.sum())} of {len(st)} regions)", transform=ax.transAxes,
        ha="right", fontsize=15, color="#B45309", fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "slide_era5_step.png", dpi=200, transparent=True)
plt.close(fig)
print("ERA5 step significant:", list(st.loc[sig, "region"]))
