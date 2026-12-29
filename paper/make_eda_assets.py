"""Build the EDA figure and table for the paper from the EDA result files in results/eda/tables.

    .venv/bin/python paper/make_eda_assets.py

Writes paper/figures/fig_eda4.pdf, paper/tab_eda.tex and paper/eda_numbers.txt.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
T = ROOT / "results" / "eda" / "tables"
sys.path.insert(0, str(ROOT / "src"))
from spi import reference_for, spi  # noqa: E402

cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
EV = cfg["events"]
rm = pd.read_csv(ROOT / "data/processed/region_monthly.csv")
rm["month"] = pd.PeriodIndex(rm["month"], freq="M")
rain = rm.pivot(index="month", columns="region", values="precip_mm").dropna()
regions = list(rain.columns)
out = []

plt.rcParams.update({"font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "serif"})
fig, grid = plt.subplots(2, 2, figsize=(7.2, 4.6))
ax = [grid[0, 0], grid[0, 1], grid[1, 0]]

# (a) share of regions in drought, by month of the window, per event
style = {"E1997": ("#D55E00", "1997–98"), "E2015": ("#0072B2", "2015–16"), "NEUTRAL": ("#7f7f7f", "Neutral 2012–13")}
for e, (col, lab) in style.items():
    rs, re_ = reference_for(EV[e]["origin_start"], cfg["target"]["reference_years"])
    S = pd.concat({c: spi(rain[c], 3, rs, re_) for c in regions}, axis=1)
    a = pd.Period(EV[e]["origin_start"], "M") + 1
    b = pd.Period(EV[e]["origin_end"], "M") + 3
    share = (S.loc[a:b] <= -1).mean(axis=1) * 100
    ax[0].plot(range(len(share)), share.values, color=col, lw=1.4, label=lab)
    out.append(f"(a) {e}: peak share of regions with SPI-3<=-1 = {share.max():.0f}% in {share.idxmax()}; "
               f"first month >=50%: {next((str(i) for i, v in share.items() if v >= 50), 'never')}; "
               f"months {a}..{b}")
ax[0].set_xticks(range(0, 13, 3))
ax[0].set_xticklabels(["Aug", "Nov", "Feb", "May", "Aug"])
ax[0].set_ylabel("Regions with SPI-3 ≤ −1 (%)")
ax[0].set_xlabel("Target month (first window month = Aug)")
ax[0].legend(frameon=False, fontsize=6.5, loc="upper left")
ax[0].set_title("(a) Drought extent", fontsize=8)

# (b) ERA5 annual rain by decade vs 1979-2008, northern/central vs Visayas+Mindanao
ann = rain.groupby(rain.index.year).sum()
ann = ann.loc[1940:2025]
north = ["NCR", "CAR", "R01", "R02", "R03", "R4A", "MIMAROPA", "R05"]
south = [c for c in regions if c not in north]
ref = ann.loc[1979:2008].mean()
rel = 100 * (ann / ref - 1)
dec = rel.groupby((rel.index // 10) * 10).mean()
dec = dec.loc[1940:2020]
for grp, col, lab in [(north, "#D55E00", f"Luzon, MIMAROPA, Bicol ({len(north)})"),
                      (south, "#0072B2", f"Visayas, Mindanao ({len(south)})")]:
    ax[1].plot(dec.index + 5, dec[grp].mean(axis=1), "o-", color=col, ms=3, lw=1.2, label=lab)
ax[1].axhline(0, color="k", lw=0.6)
ax[1].set_xlabel("Decade")
ax[1].set_ylabel("Annual rain vs 1979–2008 (%)")
ax[1].legend(frameon=False, fontsize=6, loc="upper left")
ax[1].set_title("(b) ERA5 rainfall by decade", fontsize=8)
ax[1].set_xticks(range(1945, 2026, 20))
ax[1].set_xticklabels([str(x - 5) + "s" for x in range(1945, 2026, 20)])
d1960 = dec.loc[1960]
out.append("(b) 1960s vs 1979-2008, mean over regions: north %.1f%%, south %.1f%%" %
           (d1960[north].mean(), d1960[south].mean()))
step = pd.read_csv(T / "12_pre_post_1979_step.csv")
step["north"] = step.region.isin(north)
sig = step[step.welch_p < 0.05]
out.append("(b) 1950-78 vs 1979-2008 step: significant (Welch p<0.05) in %d of %d regions: %s; pct_diff range %.1f..%.1f; "
           "non-significant: %s" % (len(sig), len(step), ",".join(sig.region), sig.pct_diff.min(), sig.pct_diff.max(),
                                    ",".join(step[step.welch_p >= 0.05].region)))
out.append("(b) south regions with p>=0.05: %d of %d" % (int(step[~step.north & (step.welch_p >= 0.05)].shape[0]), len(south)))

# (c) lag-3 ONI vs SPI-3 correlation by calendar month of the SPI target (1979-2026)
seas = pd.read_csv(T / "19_oni_lag3_spi3_by_month.csv", index_col=0)
mean, lo, hi = seas.mean(), seas.min(), seas.max()
x = np.arange(1, 13)
ax[2].fill_between(x, lo.values, hi.values, color="#56B4E9", alpha=0.35, lw=0, label="17-region range")
ax[2].plot(x, mean.values, color="#0072B2", lw=1.4, label="Mean")
ax[2].axhline(0, color="k", lw=0.6)
ax[2].set_xticks([1, 3, 5, 7, 9, 11])
ax[2].set_xticklabels(["Jan", "Mar", "May", "Jul", "Sep", "Nov"])
ax[2].set_xlabel("Calendar month of SPI-3")
ax[2].set_ylabel("r (ONI 3 months earlier)")
ax[2].legend(frameon=False, fontsize=6.5, loc="lower right")
ax[2].set_title("(c) ONI–SPI-3 correlation", fontsize=8)
out.append("(c) mean r by month: " + ", ".join(f"{m}:{v:.2f}" for m, v in zip(x, mean.values)))
out.append("(c) Jul-Sep mean r: %.2f; Jan-May mean r: %.2f" % (mean.loc[["7", "8", "9"]].mean(), mean.loc[["1", "2", "3", "4", "5"]].mean()))
# (d) annual rain and mean temperature, 5-year centred means, per region (grey) and 17-region mean (black)
spec = grid[1, 1].get_subplotspec()
grid[1, 1].remove()
top, bottom = spec.subgridspec(2, 1, hspace=0.12).subplots(sharex=True)
temp_ann = rm.pivot(index="month", columns="region", values="tmean_c").reindex(rain.index)
temp_ann = temp_ann.groupby(temp_ann.index.year).mean().loc[1940:2025]
for a_, series, lab in [(top, ann, "Rain (mm/yr)"), (bottom, temp_ann, "Temp. (°C)")]:
    sm = series.rolling(5, center=True, min_periods=5).mean()
    a_.plot(sm.index, sm.values, color="0.7", lw=0.5)
    a_.plot(sm.index, sm.mean(axis=1), color="k", lw=1.3)
    a_.axvline(1979, color="k", ls=":", lw=0.8)
    for y in (1982, 1997, 2015):
        a_.axvspan(y - 0.5, y + 0.5, color="#E69F00", alpha=0.3, lw=0)
    a_.set_ylabel(lab)
    a_.set_xlim(1940, 2025)
top.set_title("(d) Annual rainfall and temperature", fontsize=8)
bottom.set_xlabel("Year")
fig.tight_layout(pad=0.4, w_pad=0.8, h_pad=1.0)
fig.savefig(P / "figures" / "fig_eda4.pdf")

sys.path.insert(0, str(ROOT / "extra"))
import run_extra  # noqa: E402,F401  (adds E2009, E2018, E2023, RECENT to the event dict, in memory only)
EVX = dict(cfg["events"]); EVX.update(run_extra.EXTRA)
temp = rm.pivot(index="month", columns="region", values="tmean_c").reindex(rain.index)
oni_s = rm.groupby("month")["oni"].first()
def event_row(e):
    v = EVX[e]
    rs, re_ = reference_for(v["origin_start"], cfg["target"]["reference_years"])
    a, b = pd.Period(v["origin_start"], "M") + 1, pd.Period(v["origin_end"], "M") + 3
    S = pd.concat({c: spi(rain[c], 3, rs, re_) for c in regions}, axis=1).loc[a:b]
    refp = rain.loc[rs:re_]; reft = temp.loc[rs:re_]
    clim = refp.groupby(refp.index.month).mean(); climt = reft.groupby(reft.index.month).mean()
    Pw, Tw = rain.loc[a:b], temp.loc[a:b]
    pa = [100 * (Pw[c].sum() / clim[c].reindex(Pw.index.month).sum() - 1) for c in regions]
    ta = [(Tw[c].values - climt[c].reindex(Tw.index.month).values).mean() for c in regions]
    w = oni_s.loc[pd.Period(v["origin_start"], "M") - 6: pd.Period(v["origin_end"], "M") + 3]
    return dict(peak=w.max(), anyd=int((S.min() <= -1).sum()), share=100 * (S <= -1).stack().mean(), minspi=S.min().median(),
                rain=np.median(pa), temp=np.median(ta))
rows = []
for e, lab in [("E1982", "1982--83$^{a}$"), ("E1997", "1997--98"), ("E2009", "2009--10"), ("E2015", "2015--16"),
               ("E2018", "2018--19 (weak)"), ("E2023", "2023--24"), ("NEUTRAL", "Neutral 2012--13"), ("RECENT", "Recent 2025--26$^{b}$")]:
    r = event_row(e)
    out.append(f"event row {e}: {r}")
    rows.append(f"{lab} & {r['peak']:.2f} & {r['anyd']}/17 & {r['share']:.0f}\\% & {r['minspi']:.2f} & {r['rain']:+.0f}\\% & {r['temp']:+.2f} \\\\ \\hline")
rows = [r.replace(" -", " $-$").replace("&-", "& $-$") for r in rows]
tex = r"""\begin{table}[t]
\caption{Drought Conditions in the Event Windows (17 Regions)}
\label{tab:eda}
\centering\small
\renewcommand{\arraystretch}{1.1}
\begin{adjustbox}{max width=\columnwidth}
\begin{tabular}{|l|c|c|c|c|c|c|}
\hline
\textbf{Window} & \textbf{ONI peak} & \textbf{Regions hit} & \textbf{Months in drought} & \textbf{Worst SPI-3} & \textbf{Rain} & \textbf{Warming} \\ \hline
""" + "\n".join(rows) + r"""
\end{tabular}
\end{adjustbox}
\par\smallskip{\footnotesize Each row is one window (13 months; 10 for the recent window). Regions hit: regions with at least one drought month (SPI-3 $\le -1$). Months in drought: share of region-months in drought. Worst SPI-3, rain change and warming ($^\circ$C) are typical (median) values per region, against the window's own 30-year normal. $^{a}$Not run: SPI hits its floor ($-4.75$) in several regions. $^{b}$Targets Nov 2025--Oct 2026, after the models were released.}
\end{table}
"""
(P / "tab_eda.tex").write_text(tex)

ex = pd.read_csv(T / "15b_spi_extremes_by_event.csv").set_index("event")

san = pd.read_csv(T / "14_spi_reference_sanity.csv")
out.append("SPI in reference: P(SPI<=-1) range %.3f..%.3f (nominal 0.159); mean %.2f..%.2f; sd %.2f..%.2f" %
           (san.frac_le_minus1.min(), san.frac_le_minus1.max(), san["mean"].min(), san["mean"].max(), san["sd"].min(), san["sd"].max()))
out.append("E2015 shares: " + ", ".join(f"{e}:{100*ex.loc[e,'share_le_m1']:.1f}%" for e in ex.index))
cc = pd.read_csv(T / "17_region_spi3_correlation.csv", index_col=0)
iu = np.triu_indices(len(cc), 1)
out.append("cross-region SPI-3 correlation (E-period file): mean %.2f, min %.2f" % (cc.values[iu].mean(), cc.values[iu].min()))
lag = pd.read_csv(T / "18_oni_spi3_lag_correlation.csv")
for per in ["1950-2026", "1979-2026"]:
    b = lag[lag.period == per].sort_values("r").groupby("region").first()
    out.append(f"best-lag r {per}: " + ", ".join(f"{r}:{v.r:.2f}@{int(v.lag)}" for r, v in b.sort_values('r').iterrows()))
(P / "eda_numbers.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
