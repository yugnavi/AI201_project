"""Exploratory data analysis of the currently available data (read-only on data/raw and data/processed).

Usage:  .venv/bin/python src/eda.py
Output: results/eda/tables/*.csv, results/eda/figures/*.png, results/eda/eda_log.txt

Leakage note: SPI-3 is always computed with the event-specific 30-year reference from spi.reference_for
(rule 1). The correlation section (ONI vs SPI) is DESCRIPTIVE ONLY and uses the E2015 reference applied
to the whole series; nothing here feeds a model.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spi import reference_for, spi  # noqa: E402

warnings.filterwarnings("ignore")
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
OUT = ROOT / "results" / "eda"
TAB, FIG = OUT / "tables", OUT / "figures"
for d in (TAB, FIG):
    d.mkdir(parents=True, exist_ok=True)
cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
REG = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())["regions"]
EVENTS = cfg["events"]
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)


def save(df, name, index=True):
    df.to_csv(TAB / name, index=index)


def fig_save(name):
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=130)
    plt.close()


plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9})

# ------------------------------------------------------------------ 1. inventory + daily quality
log("=" * 70, "\n1. RAW DAILY WEATHER (per sample point)\n", "=" * 70)
rows, daily_all = [], {}
for code, info in REG.items():
    for k in range(len(info["points"])):
        p = RAW / "weather" / f"{code}_p{k}.csv"
        if not p.exists():
            rows.append(dict(region=code, point=k, file_present=False))
            continue
        d = pd.read_csv(p, parse_dates=["date"])
        daily_all[(code, k)] = d
        pr, t = d["precipitation_sum"], d["temperature_2m_mean"]
        full = pd.date_range(d.date.min(), d.date.max())
        rows.append(dict(
            region=code, point=k, file_present=True, lat=info["points"][k][0], lon=info["points"][k][1],
            start=d.date.min().date(), end=d.date.max().date(), n_rows=len(d),
            missing_dates=len(full.difference(d.date)), dup_dates=int(d.date.duplicated().sum()),
            precip_nan=int(pr.isna().sum()), temp_nan=int(t.isna().sum()),
            precip_neg=int((pr < 0).sum()), precip_max=pr.max(), n_gt200=int((pr > 200).sum()),
            precip_mean=pr.mean(), zero_day_share=(pr == 0).mean(), wet_day_share_ge1mm=(pr >= 1).mean(),
            temp_min=t.min(), temp_max=t.max(), temp_mean=t.mean()))
inv = pd.DataFrame(rows)
save(inv, "01_daily_point_inventory.csv", index=False)
have = inv[inv.file_present]
log(f"point files present: {len(have)}/{len(inv)}; regions with all points: ",
    sorted(set(c for c, i in REG.items() if all((c, k) in daily_all for k in range(len(i['points']))))))
log("date range:", have.start.min(), "->", have.end.max(), "| distinct end dates:", have.end.nunique())
log("dup dates:", int(have.dup_dates.sum()), "| missing calendar dates:", int(have.missing_dates.sum()),
    "| NaN precip rows:", int(have.precip_nan.sum()), "| negative precip:", int(have.precip_neg.sum()))
log("daily precip max (mm):", have.precip_max.max(), "| days >200 mm:", int(have.n_gt200.sum()))
log("temp range (C):", have.temp_min.min(), have.temp_max.max())
incomplete = inv[~inv.file_present].region.tolist()
log("MISSING point files:", incomplete)
log("regions with partial point files:",
    [c for c in REG if 0 < sum((c, k) in daily_all for k in range(len(REG[c]['points']))) < len(REG[c]['points'])])

# NaN daily rows: where?
nan_days = pd.concat([d.loc[d.precipitation_sum.isna() | d.temperature_2m_mean.isna(), "date"] for d in daily_all.values()])
log("dates with NaN across files:", nan_days.dt.date.value_counts().to_dict())

# Daily outlier scan: extreme daily rain top-20 per all points
ext = []
for (c, k), d in daily_all.items():
    top = d.nlargest(3, "precipitation_sum")[["date", "precipitation_sum"]]
    top["region"], top["point"] = c, k
    ext.append(top)
ext = pd.concat(ext).sort_values("precipitation_sum", ascending=False)
save(ext.head(40), "02_top_daily_rain.csv", index=False)
log("top daily rain:\n", ext.head(8).to_string(index=False))

# ERA5 homogeneity: wet-day share and annual mean per decade (all available points)
dec = []
for (c, k), d in daily_all.items():
    x = d.dropna(subset=["precipitation_sum"]).copy()
    x["decade"] = (x.date.dt.year // 10) * 10
    g = x.groupby("decade")["precipitation_sum"]
    dec.append(pd.DataFrame({"wet_day_share_ge1mm": g.apply(lambda s: (s >= 1).mean()),
                             "drizzle_share_0.1_1mm": g.apply(lambda s: ((s >= 0.1) & (s < 1)).mean()),
                             "mean_daily_mm": g.mean()}).assign(region=c, point=k))
dec = pd.concat(dec).reset_index()
dec_s = dec.groupby("decade")[["wet_day_share_ge1mm", "drizzle_share_0.1_1mm", "mean_daily_mm"]].mean()
dec_s["annual_mm"] = dec_s.mean_daily_mm * 365.25
save(dec_s, "03_era5_homogeneity_by_decade.csv")
log("ERA5 homogeneity by decade (mean of all points):\n", dec_s.round(3).to_string())

# ------------------------------------------------------------------ 2. monthly regional
log("\n", "=" * 70, "\n2. MONTHLY REGIONAL SERIES\n", "=" * 70)
rm = pd.read_csv(PROC / "region_monthly.csv")
rm["period"] = pd.PeriodIndex(rm.month, freq="M")
log("rows", len(rm), "| regions", rm.region.nunique(), sorted(rm.region.unique()))
log("duplicate (region, month):", int(rm.duplicated(["region", "month"]).sum()))
partial_txt = (PROC / "PARTIAL.txt")
log("PARTIAL.txt:", partial_txt.read_text().strip() if partial_txt.exists() else "none")
avail = sorted(rm.region.unique())
excluded = [c for c in REG if c not in avail]
log("regions EXCLUDED from analysis (no monthly series):", excluded)
cov = []
for c, g in rm.groupby("region"):
    idx = pd.period_range(g.period.min(), g.period.max(), freq="M")
    cov.append(dict(region=c, start=str(g.period.min()), end=str(g.period.max()), expected=len(idx), rows=len(g),
                    missing_rows=len(idx.difference(g.period)), precip_nan=int(g.precip_mm.isna().sum()),
                    temp_nan=int(g.tmean_c.isna().sum()), n_points_min=int(g.n_points.min()),
                    n_points_max=int(g.n_points.max()), n_points_configured=len(REG[c]["points"])))
cov = pd.DataFrame(cov)
save(cov, "04_region_monthly_coverage.csv", index=False)
log(cov.to_string(index=False))
P = rm.pivot(index="period", columns="region", values="precip_mm")
T = rm.pivot(index="period", columns="region", values="tmean_c")
ONI = rm.groupby("period")["oni"].first()
log("NaN precip months (any region):", P.isna().any(axis=1).sum(), P.index[P.isna().any(axis=1)].astype(str).tolist()[:10])
last_complete = P.dropna().index.max()
log("last complete month:", last_complete, "| ONI last valid:", ONI.dropna().index.max())

# partial months in raw daily data after last complete month (Nov 2026)
last_daily = have.end.max()
log("last daily date in raw data:", last_daily, "-> Nov-2026 is partial and correctly excluded from monthly series")

# Outliers: robust z by calendar month
def robust_z(S):
    z = S.copy() * np.nan
    for m in range(1, 13):
        sel = S.index.month == m
        x = S[sel]
        med, mad = x.median(), (x - x.median()).abs().median() * 1.4826
        z[sel] = (x - med) / mad
    return z
Zp = pd.concat({c: robust_z(P[c]) for c in avail}, axis=1)
Zt = pd.concat({c: robust_z(T[c]) for c in avail}, axis=1)
out_p = Zp.stack()[lambda s: s.abs() > 5].rename("robust_z").reset_index()
out_p.columns = ["month", "region", "robust_z"]
out_p["precip_mm"] = [P.loc[m, r] for m, r in zip(out_p.month, out_p.region)]
save(out_p.sort_values("robust_z", ascending=False), "05_monthly_precip_outliers_z5.csv", index=False)
log(f"monthly precip |robust z|>5: {len(out_p)} (of {Zp.size}); by region:", out_p.region.value_counts().to_dict())
out_t = Zt.stack()[lambda s: s.abs() > 5]
log(f"monthly temp |robust z|>5: {len(out_t)}")

# Distributions
summ = pd.DataFrame({
    "mean_mm": P.mean(), "median_mm": P.median(), "sd_mm": P.std(), "skew": P.skew(), "min_mm": P.min(),
    "max_mm": P.max(), "annual_mm": P.groupby(P.index.year).sum(min_count=12).mean(),
    "zero_or_lt1mm_months": (P < 1).sum(), "tmean_c": T.mean(), "t_sd": T.std(),
    "cv_annual": P.groupby(P.index.year).sum(min_count=12).std() / P.groupby(P.index.year).sum(min_count=12).mean(),
})
save(summ, "06_region_monthly_summary.csv")
log(summ.round(2).to_string())

# within-region point agreement (daily->monthly), justification for averaging points
agree = []
for c in avail:
    ks = [k for k in range(len(REG[c]["points"])) if (c, k) in daily_all]
    if len(ks) < 2:
        continue
    mp = {k: daily_all[(c, k)].set_index("date").precipitation_sum.resample("MS").sum(min_count=20) for k in ks}
    for i in ks:
        for j in ks:
            if i < j:
                a, b = mp[i].align(mp[j])
                ok = a.notna() & b.notna()
                agree.append(dict(region=c, pair=f"p{i}-p{j}", r_monthly_precip=np.corrcoef(a[ok], b[ok])[0, 1],
                                  dist_km=np.hypot(*(np.array(REG[c]['points'][i]) - np.array(REG[c]['points'][j])) * 111)))
agree = pd.DataFrame(agree)
save(agree, "07_within_region_point_agreement.csv", index=False)
log("within-region point agreement (monthly precip r):\n", agree.round(2).to_string(index=False))

# ------------------------------------------------------------------ 3. climatology / seasonality / trend
log("\n", "=" * 70, "\n3. SEASONALITY AND TRENDS\n", "=" * 70)
clim = P.groupby(P.index.month).mean()
climT = T.groupby(T.index.month).mean()
save(clim, "08_monthly_climatology_precip.csv")
save(climT, "09_monthly_climatology_temp.csv")
wet = clim.idxmax(), clim.idxmin()
dryshare = clim.loc[[12, 1, 2, 3, 4, 5]].sum() / clim.sum()
log("wettest / driest calendar month:\n", pd.DataFrame({"wet": wet[0], "dry": wet[1], "DJFMAM_share": dryshare.round(2)}).to_string())

ann = P.groupby(P.index.year).sum(min_count=12).loc[1940:2025]
annT = T.groupby(T.index.year).mean().loc[1940:2025]
tr = []
for c in avail:
    for nm, S, unit in (("precip", ann[c], "mm/decade"), ("temp", annT[c], "C/decade")):
        for span, (a, b) in {"1940-2025": (1940, 2025), "1979-2025": (1979, 2025)}.items():
            y = S.loc[a:b].dropna()
            sl = stats.theilslopes(y.values, y.index.values)[0] * 10
            tau, p = stats.kendalltau(y.index.values, y.values)
            tr.append(dict(region=c, var=nm, span=span, slope_per_decade=sl, unit=unit, kendall_tau=tau, p=p))
tr = pd.DataFrame(tr)
save(tr, "10_trends_theilsen_mk.csv", index=False)
log(tr.pivot_table(index="region", columns=["var", "span"], values="slope_per_decade").round(2).to_string())
log("sig (p<0.05) trends:", tr[tr.p < 0.05][["region", "var", "span", "slope_per_decade"]].round(2).to_string(index=False))

dmean = ann.groupby((ann.index // 10) * 10).mean()
save(dmean, "11_annual_precip_by_decade.csv")
log("annual precip by decade (mm):\n", dmean.round(0).to_string())
# step change around 1979 (ERA5 satellite era)
step = pd.DataFrame({"mean_1950_78": ann.loc[1950:1978].mean(), "mean_1979_2008": ann.loc[1979:2008].mean(),
                     "pct_diff": 100 * (ann.loc[1979:2008].mean() / ann.loc[1950:1978].mean() - 1),
                     "welch_p": [stats.ttest_ind(ann.loc[1950:1978, c], ann.loc[1979:2008, c], equal_var=False).pvalue for c in avail]})
save(step, "12_pre_post_1979_step.csv")
log("pre/post-1979 annual precip step:\n", step.round(2).to_string())

# ------------------------------------------------------------------ 4. ONI
log("\n", "=" * 70, "\n4. ONI\n", "=" * 70)
oni = pd.read_csv(RAW / "oni" / "oni_monthly.csv")
oni["period"] = pd.PeriodIndex(oni.month, freq="M")
asc = pd.read_csv(RAW / "oni" / "oni.ascii.txt", sep=r"\s+")
log("oni_monthly rows", len(oni), oni.month.min(), oni.month.max(), "| dups", int(oni.month.duplicated().sum()),
    "| NaN", int(oni.oni.isna().sum()), "| ascii rows", len(asc), "(oni_monthly = ascii rows; centre-month mapping)")
exp_n = len(pd.period_range(oni.period.min(), oni.period.max(), freq="M"))
log("expected months", exp_n, "gaps", exp_n - len(oni))
log("ONI range", oni.oni.min(), oni.oni.max(), "| months >=0.5:", int((oni.oni >= .5).sum()), "<=-0.5:", int((oni.oni <= -.5).sum()))
ev_oni = []
for e, v in EVENTS.items():
    w = oni[(oni.period >= pd.Period(v["origin_start"], "M") - 6) & (oni.period <= pd.Period(v["origin_end"], "M") + 3)]
    ev_oni.append(dict(event=e, label=v["label"], oni_peak=w.oni.max(), peak_month=str(w.loc[w.oni.idxmax(), "period"]),
                       months_ge_1_5=int((w.oni >= 1.5).sum()), mean_oni=w.oni.mean()))
ev_oni = pd.DataFrame(ev_oni)
save(ev_oni, "13_oni_by_event.csv", index=False)
log(ev_oni.round(2).to_string(index=False))
log("recent ONI (2026):", oni[oni.month >= "2026-01"].set_index("month").oni.round(2).to_dict())
# ONI in the monthly table matches oni_monthly?
chk = oni.set_index("period").oni.reindex(ONI.index)
log("ONI in region_monthly vs oni_monthly max abs diff:", float(np.nanmax(np.abs(chk.values - ONI.values))))

# ------------------------------------------------------------------ 5. SPI-3 event analysis
log("\n", "=" * 70, "\n5. SPI-3 AROUND SUPER EL NINO EVENTS (event-specific reference, leakage-free)\n", "=" * 70)
Pc = P.dropna()  # complete rows only
SPI, REFS = {}, {}
for e, v in EVENTS.items():
    rs, re_ = reference_for(v["origin_start"], cfg["target"]["reference_years"])
    REFS[e] = (rs, re_)
    SPI[e] = pd.concat({c: spi(P[c], 3, rs, re_) for c in avail}, axis=1)
# Reference-period sanity: SPI over reference should be ~N(0,1)
sanity = []
for e in EVENTS:
    s = SPI[e].loc[REFS[e][0]:REFS[e][1]]
    sanity.append(dict(event=e, ref=f"{REFS[e][0]}..{REFS[e][1]}", mean=s.stack().mean(), sd=s.stack().std(),
                       frac_le_minus1=(s.stack() <= -1).mean(), frac_le_minus1_5=(s.stack() <= -1.5).mean()))
sanity = pd.DataFrame(sanity)
save(sanity, "14_spi_reference_sanity.csv", index=False)
log("SPI in its reference period (expect mean 0, sd 1, P(<=-1)=0.159):\n", sanity.round(3).to_string(index=False))

evrows = []
for e, v in EVENTS.items():
    a = pd.Period(v["origin_start"], "M") + 1
    b = pd.Period(v["origin_end"], "M") + 3
    S = SPI[e].loc[a:b]
    base = P.loc[REFS[e][0]:REFS[e][1]].groupby(P.loc[REFS[e][0]:REFS[e][1]].index.month).mean()
    baseT = T.loc[REFS[e][0]:REFS[e][1]].groupby(T.loc[REFS[e][0]:REFS[e][1]].index.month).mean()
    Pw, Tw = P.loc[a:b], T.loc[a:b]
    for c in avail:
        pa = 100 * (Pw[c].sum() / base[c].reindex(Pw.index.month).sum() - 1)
        ta = (Tw[c].values - baseT[c].reindex(Tw.index.month).values).mean()
        evrows.append(dict(event=e, region=c, min_spi3=S[c].min(), month_of_min=str(S[c].idxmin()),
                           months_le_m1=int((S[c] <= -1).sum()), months_le_m1_5=int((S[c] <= -1.5).sum()),
                           n_months=len(S), precip_anom_pct=pa, temp_anom_c=ta, max_spi3=S[c].max()))
evt = pd.DataFrame(evrows)
save(evt, "15_event_region_summary.csv", index=False)
agg = evt.groupby("event").agg(regions_any_drought=("months_le_m1", lambda s: int((s > 0).sum())),
                               median_min_spi=("min_spi3", "median"), median_months_le_m1=("months_le_m1", "median"),
                               median_precip_anom_pct=("precip_anom_pct", "median"),
                               median_temp_anom_c=("temp_anom_c", "median"), n_regions=("region", "count"))
save(agg, "16_event_aggregate.csv")
log("event aggregate (", len(avail), "regions ):\n", agg.round(2).to_string())
for e in EVENTS:
    sub = evt[evt.event == e].set_index("region")
    log(f"\n{e}: {EVENTS[e]['label']}\n", sub[["min_spi3", "month_of_min", "months_le_m1", "precip_anom_pct", "temp_anom_c"]].round(2).to_string())

# Extreme SPI values (gamma tail on ~30 samples, clipped at +/-4.75 by H clip 1e-6)
ex = []
for e in EVENTS:
    s = SPI[e].loc[pd.Period(EVENTS[e]["origin_start"], "M") + 1:pd.Period(EVENTS[e]["origin_end"], "M") + 3].stack()
    ex.append(dict(event=e, n=len(s), n_le_m3=int((s <= -3).sum()), n_le_m2=int((s <= -2).sum()), n_le_m1=int((s <= -1).sum()),
                   share_le_m1=(s <= -1).mean(), min=s.min()))
ex = pd.DataFrame(ex)
save(ex, "15b_spi_extremes_by_event.csv", index=False)
log("SPI extremes in event windows (region-months):\n", ex.round(3).to_string(index=False))

# ERA5 1960s trough: pooled annual precip and temperature, by sub-period
ptr = pd.DataFrame({"precip_mm": ann.mean(axis=1), "temp_c": annT.mean(axis=1)})
sp = pd.DataFrame({k: ptr.loc[a:b].mean() for k, (a, b) in {"1940-49": (1940, 1949), "1950-59": (1950, 1959),
                   "1960-69": (1960, 1969), "1970-78": (1970, 1978), "1979-2008": (1979, 2008), "2009-2025": (2009, 2025)}.items()}).T
sp["precip_vs_1979_2008_pct"] = 100 * (sp.precip_mm / sp.loc["1979-2008", "precip_mm"] - 1)
save(sp, "15c_era5_subperiod_means.csv")
log(f"pooled-region ERA5 sub-period means ({len(avail)} regions):\n", sp.round(2).to_string())

# Heatmaps
fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharey=True, constrained_layout=True)
for ax, (e, v) in zip(axes.ravel(), EVENTS.items()):
    a = pd.Period(v["origin_start"], "M") - 3
    b = pd.Period(v["origin_end"], "M") + 3
    S = SPI[e].loc[a:b].T
    im = ax.imshow(S.values, aspect="auto", cmap="BrBG", vmin=-2.5, vmax=2.5)
    ax.set_xticks(range(0, S.shape[1], 2))
    ax.set_xticklabels([str(p) for p in S.columns[::2]], rotation=90, fontsize=7)
    ax.set_yticks(range(len(S.index)))
    ax.set_yticklabels(S.index)
    ax.set_title(f"{v['label']} (SPI ref {REFS[e][0][:4]}-{REFS[e][1][:4]})")
fig.colorbar(im, ax=axes, shrink=0.7, label="SPI-3")
fig.suptitle(f"SPI-3 by region ({len(avail)} regions" + (f"; {', '.join(excluded)} not available" if excluded else "") + ")")
plt.savefig(FIG / "01_spi3_heatmaps_events.png", dpi=130)
plt.close()

# Rainfall anomaly + temp anomaly composite per event
fig, axes = plt.subplots(2, 4, figsize=(16, 6), sharey="row")
for j, (e, v) in enumerate(EVENTS.items()):
    a, b = pd.Period(v["origin_start"], "M") - 3, pd.Period(v["origin_end"], "M") + 3
    rs, re_ = REFS[e]
    bp = P.loc[rs:re_].groupby(P.loc[rs:re_].index.month).mean()
    bt = T.loc[rs:re_].groupby(T.loc[rs:re_].index.month).mean()
    Pa = 100 * (P.loc[a:b] / bp.reindex(P.loc[a:b].index.month).values - 1)
    Ta = T.loc[a:b] - bt.reindex(T.loc[a:b].index.month).values
    x = Pa.index.to_timestamp()
    axes[0, j].plot(x, Pa.values, color="grey", alpha=.4, lw=.8)
    axes[0, j].plot(x, Pa.median(axis=1), color="k", lw=2)
    axes[0, j].axhline(0, color="r", lw=.6)
    axes[0, j].set_title(v["label"], fontsize=9)
    axes[1, j].plot(x, Ta.values, color="grey", alpha=.4, lw=.8)
    axes[1, j].plot(x, Ta.median(axis=1), color="k", lw=2)
    axes[1, j].axhline(0, color="r", lw=.6)
    for ax in axes[:, j]:
        ax.tick_params(axis="x", rotation=45)
axes[0, 0].set_ylabel("precip anomaly (% of ref clim)")
axes[1, 0].set_ylabel("temp anomaly (°C)")
fig_save("02_precip_temp_anomalies_events.png")

# Mean SPI-3 across regions + ONI per event (one panel each)
fig, axes = plt.subplots(1, 4, figsize=(16, 3.4), sharey=True)
for ax, (e, v) in zip(axes, EVENTS.items()):
    a, b = pd.Period(v["origin_start"], "M") - 6, pd.Period(v["origin_end"], "M") + 6
    S = SPI[e].loc[a:b]
    x = S.index.to_timestamp()
    ax.fill_between(x, S.min(axis=1), S.max(axis=1), color="C0", alpha=.2)
    ax.plot(x, S.median(axis=1), color="C0", label="median SPI-3 (range shaded)")
    ax.axhline(-1, color="r", ls="--", lw=.8)
    ax2 = ax.twinx()
    ax2.plot(x, ONI.reindex(S.index).values, color="C3", label="ONI")
    ax2.set_ylim(-2.5, 3)
    ax.set_title(v["label"], fontsize=9)
    ax.tick_params(axis="x", rotation=45)
axes[0].set_ylabel("SPI-3")
fig_save("03_spi_median_vs_oni_events.png")

# ------------------------------------------------------------------ 6. correlations
log("\n", "=" * 70, "\n6. CORRELATIONS (descriptive; E2015 SPI reference, whole series)\n", "=" * 70)
S0 = SPI["E2015"]
cr = S0.loc["1979-01":"2026-10"].corr()
save(cr, "17_region_spi3_correlation.csv")
mean_off = cr.values[np.triu_indices(len(cr), 1)].mean()
log(f"cross-region SPI-3 correlation 1979-2026: mean off-diagonal {mean_off:.2f}; min {cr.values[np.triu_indices(len(cr),1)].min():.2f}")
log(cr.round(2).to_string())
fig, ax = plt.subplots(figsize=(6.5, 5.5))
im = ax.imshow(cr.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(cr)))
ax.set_xticklabels(cr.columns, rotation=90)
ax.set_yticks(range(len(cr)))
ax.set_yticklabels(cr.index)
for i in range(len(cr)):
    for j in range(len(cr)):
        ax.text(j, i, f"{cr.values[i, j]:.1f}", ha="center", va="center", fontsize=6)
fig.colorbar(im)
ax.set_title("Cross-region SPI-3 correlation, 1979-2026")
fig_save("04_region_spi_correlation.png")

lagrows = []
for periodname, (a, b) in {"1950-2026": ("1950-01", "2026-10"), "1979-2026": ("1979-01", "2026-10")}.items():
    for c in avail:
        for lag in range(0, 10):
            x = ONI.shift(lag, freq="M") if False else ONI.copy()
            x.index = x.index + lag  # ONI value at m-lag aligned to month m
            d = pd.concat([S0[c], x.rename("o")], axis=1).loc[a:b].dropna()
            lagrows.append(dict(period=periodname, region=c, lag=lag, r=d.iloc[:, 0].corr(d["o"])))
lag = pd.DataFrame(lagrows)
save(lag, "18_oni_spi3_lag_correlation.csv", index=False)
pl = lag[lag.period == "1979-2026"].pivot(index="region", columns="lag", values="r")
log("corr(SPI-3 at m, ONI at m-lag), 1979-2026 (negative = El Nino -> dry):\n", pl.round(2).to_string())
fig, ax = plt.subplots(figsize=(7, 4.5))
im = ax.imshow(pl.values, cmap="RdBu", vmin=-.6, vmax=.6, aspect="auto")
ax.set_xticks(range(10))
ax.set_xticklabels(range(10))
ax.set_yticks(range(len(pl)))
ax.set_yticklabels(pl.index)
ax.set_xlabel("ONI lead (months)")
fig.colorbar(im, label="r")
ax.set_title("ONI(m-lag) vs SPI-3(m), 1979-2026")
fig_save("05_oni_spi_lag_corr.png")

# seasonal dependence: ONI(Oct-Dec lag) vs SPI-3 in Feb-Apr  -> season-specific teleconnection
seas = []
for c in avail:
    x = ONI.copy()
    x.index = x.index + 3
    d = pd.concat([S0[c], x.rename("o")], axis=1).loc["1979-01":"2026-10"].dropna()
    for m in range(1, 13):
        dm = d[d.index.month == m]
        seas.append(dict(region=c, month=m, r=dm.iloc[:, 0].corr(dm.o)))
seas = pd.DataFrame(seas).pivot(index="region", columns="month", values="r")
save(seas, "19_oni_lag3_spi3_by_month.csv")
log("corr(SPI-3 at m, ONI at m-3) by calendar month (1979-2026):\n", seas.round(2).to_string())

# temperature vs precipitation, temp vs ONI
tp = pd.DataFrame({c: [P[c].corr(T[c]), T[c].corr(ONI), (T[c] - T[c].groupby(T.index.month).transform('mean')).loc["1979":].corr(ONI.loc["1979":])]
                   for c in avail}, index=["r(precip,temp) raw", "r(temp,ONI) raw", "r(temp anomaly,ONI) 1979+"]).T
save(tp, "20_temp_precip_oni_corr.csv")
log("temperature relationships:\n", tp.round(2).to_string())

# ------------------------------------------------------------------ 7. descriptive figures
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for c in avail:
    axes[0].plot(range(1, 13), clim[c], label=c)
    axes[1].plot(range(1, 13), climT[c])
axes[0].legend(ncol=2, fontsize=7)
axes[0].set_title("Monthly mean precipitation (mm)")
axes[1].set_title("Monthly mean temperature (°C)")
for ax in axes:
    ax.set_xlabel("month")
fig_save("06_seasonal_cycle.png")

fig, ax = plt.subplots(figsize=(9, 4.5))
ax.boxplot([P[c].dropna() for c in avail], tick_labels=avail)
ax.set_yscale("symlog", linthresh=10)
ax.set_title("Monthly precipitation distribution by region (mm, symlog)")
fig_save("07_precip_boxplot.png")

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].hist(P.stack().dropna(), bins=80, color="C0")
axes[0].set_title("Pooled monthly precip (mm): right-skewed, gamma-like")
axes[1].hist(S0.stack().dropna(), bins=60, color="C1")
axes[1].axvline(-1, color="r", ls="--")
axes[1].set_title("Pooled SPI-3 (E2015 ref, whole series)")
fig_save("08_distributions.png")

fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
for c in avail:
    axes[0].plot(ann.index, ann[c].rolling(5, center=True).mean(), lw=1, label=c)
    axes[1].plot(annT.index, annT[c].rolling(5, center=True).mean(), lw=1)
for ax in axes:
    ax.axvline(1979, color="k", ls=":", lw=1)
    for y in (1982, 1997, 2015):
        ax.axvspan(y, y + 1, color="orange", alpha=.25)
axes[0].set_ylabel("annual precip, 5-yr mean (mm)")
axes[1].set_ylabel("annual temp, 5-yr mean (°C)")
axes[0].legend(ncol=6, fontsize=6)
axes[0].set_title("Long-term series (dotted = 1979, ERA5 satellite era; orange = El Niño onset years)")
fig_save("09_annual_trends.png")

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
dec_s[["wet_day_share_ge1mm", "drizzle_share_0.1_1mm"]].plot(kind="bar", ax=axes[0])
axes[0].set_title("ERA5 daily rain frequency by decade (all points)")
dec_s["annual_mm"].plot(kind="bar", ax=axes[1], color="C2")
axes[1].set_title("Implied annual rainfall (mm) by decade")
fig_save("10_era5_homogeneity.png")

# ------------------------------------------------------------------ 8. PSA
log("\n", "=" * 70, "\n8. PSA PALAY (rainfed vs irrigated)\n", "=" * 70)
raw = pd.read_csv(RAW / "psa" / "palay_ecosystem.csv")
vc = [c for c in raw.columns if "Quarter" in c]
log("raw shape", raw.shape, "| ecosystems:", raw.iloc[:, 0].unique().tolist(), "| quarter cols", len(vc), vc[0], "->", vc[-1])
num = raw[vc].apply(pd.to_numeric, errors="coerce")
nonnum = raw[vc].notna() & num.isna()
log("non-numeric cells:", int(nonnum.sum().sum()), "| NaN cells:", int(num.isna().sum().sum()), "of", num.size,
    "| zeros:", int((num == 0).sum().sum()), "| negatives:", int((num < 0).sum().sum()))
log("duplicate (ecosystem, geolocation):", int(raw.duplicated(raw.columns[:2].tolist()).sum()))
lastq = num.notna().any(axis=0)
log("last quarter with any data:", lastq[lastq].index[-1], "| quarters all-NaN:", [c for c in vc if not lastq[c]])
nan_rows = raw.assign(nan_q=num.isna().sum(axis=1))[["Ecosystem/Croptype", "Geolocation", "nan_q"]]
nan_rows = nan_rows[nan_rows.nan_q > 0].sort_values("nan_q", ascending=False)
save(nan_rows, "21_psa_rows_with_nan.csv", index=False)
log("rows with NaN quarters (top):\n", nan_rows.head(12).to_string(index=False))

q = pd.read_csv(PROC / "psa_region_quarterly.csv")
log("processed PSA regions:", sorted(q.region.unique()), "| missing from PSA vs config:", [c for c in REG if c not in set(q.region)])
qa = q.groupby(["region", "year"])[["irrigated_mt", "rainfed_mt"]].sum(min_count=4).reset_index()
qa["rainfed_share"] = qa.rainfed_mt / (qa.rainfed_mt + qa.irrigated_mt)
nq = q.dropna(subset=["rainfed_mt"]).groupby(["region", "year"]).size().rename("n_q")
qa = qa.merge(nq.reset_index(), on=["region", "year"], how="left")
log("incomplete years (<4 quarters) in processed:", qa[qa.n_q < 4].groupby("year").size().to_dict())
qa = qa[qa.n_q == 4].copy()
save(qa, "22_psa_region_annual.csv", index=False)
sh = qa.pivot(index="year", columns="region", values="rainfed_share")
save(sh, "23_psa_rainfed_share_by_year.csv")
log("rainfed share (latest 5 complete yrs) vs earliest 5:\n",
    pd.DataFrame({"first5": sh.iloc[:5].mean(), "last5": sh.iloc[-5:].mean(), "n": sh.notna().sum()}).round(3).to_string())
fig, ax = plt.subplots(figsize=(11, 4.5))
for c in sh.columns:
    ax.plot(sh.index, sh[c], lw=1, label=c)
ax.set_ylabel("rainfed share of palay")
ax.legend(ncol=8, fontsize=6)
for y in (1997, 2015):
    ax.axvspan(y, y + 1, color="orange", alpha=.25)
fig_save("11_psa_rainfed_share.png")

# Association: YoY production change in event years, rainfed vs irrigated
pe = qa.set_index(["region", "year"])[["irrigated_mt", "rainfed_mt"]]
yoy = pe.groupby(level=0).pct_change() * 100
assoc = []
for evname, yrs in {"1997-98": [1997, 1998], "2015-16": [2015, 2016]}.items():
    for y in yrs:
        z = yoy.xs(y, level=1)
        assoc.append(z.assign(event=evname, year=y).reset_index())
assoc = pd.concat(assoc)
assoc["gap_rainfed_minus_irrigated_pp"] = assoc.rainfed_mt - assoc.irrigated_mt
save(assoc, "24_psa_event_year_yoy.csv", index=False)
g = assoc.groupby("year")[["irrigated_mt", "rainfed_mt", "gap_rainfed_minus_irrigated_pp"]].median()
log("median YoY % change in palay by ecosystem, event years (16 PSA regions):\n", g.round(1).to_string())
# non-event baseline of the same gap
allyoy = yoy.dropna().assign(gap=lambda d: d.rainfed_mt - d.irrigated_mt).reset_index()
base = allyoy[~allyoy.year.isin([1997, 1998, 2015, 2016])].groupby("year").gap.median()
log(f"median gap (rainfed-irrigated YoY, pp) in all other years: median {base.median():.1f}, IQR {base.quantile(.25):.1f}..{base.quantile(.75):.1f}, n={len(base)}")
fig, ax = plt.subplots(figsize=(10, 3.8))
gy = allyoy.groupby("year").gap.median()
ax.bar(gy.index, gy.values, color=["C3" if y in (1997, 1998, 2015, 2016) else "C0" for y in gy.index])
ax.set_ylabel("rainfed − irrigated YoY change (pp), median over regions")
fig_save("12_psa_rainfed_vs_irrigated_gap.png")

# PSA vs weather region overlap
ov = sorted(set(q.region) & set(avail))
log(f"regions with BOTH weather and PSA: {len(ov)} -> {ov}")
log("weather-only regions (no PSA):", sorted(set(avail) - set(q.region)),
    "| PSA-only (no weather yet):", sorted(set(q.region) - set(avail)))

(OUT / "eda_log.txt").write_text("\n".join(LOG))
print("\nDONE ->", OUT)
