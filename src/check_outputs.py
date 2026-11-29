"""Audit of existing model outputs (read-only): integrity, independent re-scoring, patterns, live-forecast sanity.

Usage: .venv/bin/python src/check_outputs.py
Output: results/eda/outputs/tables/*.csv, results/eda/outputs/figures/*.png, results/eda/outputs/outputs_log.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import score as sc  # noqa: E402
from folds import MONTHLY_CSV, QCOLS, load_monthly  # noqa: E402

OUT = ROOT / "results" / "eda" / "outputs"
TAB, FIG = OUT / "tables", OUT / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)


files = sorted((ROOT / "results" / "forecasts").glob("*.parquet"))
fc = pd.concat([pd.read_parquet(f).assign(file=f.name) for f in files], ignore_index=True)
log(f"{len(files)} parquet files, {len(fc)} rows; columns: {list(fc.columns)}")

# ---- 1. integrity
log("\n== 1. INTEGRITY ==")
key = ["event", "region", "origin", "target_month", "horizon", "model", "run"]
log("duplicate keys:", int(fc.duplicated(key).sum()))
log("NaN in quantiles:", int(fc[QCOLS].isna().sum().sum()), "| inf:", int(np.isinf(fc[QCOLS].to_numpy(float)).sum()))
q = fc[QCOLS].to_numpy(float)
cross = (np.diff(q, axis=1) < -1e-9).any(axis=1)
log(f"quantile crossing rows: {cross.sum()} ({cross.mean():.2%})")
cross_by = fc.assign(cross=cross).groupby(["model", "run"]).cross.sum()
log("crossing by model/run:", cross_by[cross_by > 0].to_dict())
log("quantile range:", q.min().round(2), q.max().round(2))
spread = (fc["q0.9"] - fc["q0.1"])
sp = fc.assign(spread=spread).groupby(["model", "run"]).spread.agg(["mean", "min"]).round(2)
log("80% interval width (q0.9-q0.1) by model/run:\n", sp.to_string())
cnt = fc.groupby(["event", "model", "run"]).agg(rows=("region", "size"), regions=("region", "nunique"),
                                                 origins=("origin", "nunique"), horizons=("horizon", "nunique"))
cnt.to_csv(TAB / "01_counts.csv")
log("rows per event/model/run (expected: N regions x 11 origins x 3 horizons for backtests, N x 3 live):\n",
    cnt.reset_index().groupby(["event", "rows"]).size().to_string())
odd = cnt[(cnt.regions != cnt.regions.max()) | (cnt.horizons != 3)]
log("combos with unexpected coverage:", odd.reset_index().values.tolist() if len(odd) else "none")
log("missing model/run combos per event:")
combos = fc.groupby("event").apply(lambda g: sorted(set(zip(g.model, g.run))), include_groups=False)
allc = sorted(set(c for v in combos for c in v))
for e, v in combos.items():
    log(f"  {e}: missing {sorted(set(allc) - set(v))}")

# leakage structural checks
fc["o"] = pd.PeriodIndex(fc.origin, freq="M")
fc["t"] = pd.PeriodIndex(fc.target_month, freq="M")
log("target = origin + horizon for all rows:", bool(((fc.t - fc.o).apply(lambda x: x.n) == fc.horizon).all()))
bt = fc[fc.event != "LIVE"]
from folds import CFG  # noqa: E402
for e, v in CFG["events"].items():
    if e == "LIVE":
        continue
    g = bt[bt.event == e]
    if len(g):
        ok = (g.o.min() == pd.Period(v["origin_start"], "M")) and (g.o.max() == pd.Period(v["origin_end"], "M"))
        log(f"  {e}: origins {g.o.min()}..{g.o.max()} matches config: {ok}")

# ---- 2. independent re-score vs saved tables
log("\n== 2. RE-SCORE vs results/scores/headline.csv ==")
bt = fc[fc.event != "LIVE"].drop(columns=["o", "t", "file"])
mon = load_monthly(MONTHLY_CSV)
df = sc.add_metrics(sc.attach_observed(bt, mon))
log("rows with observation:", len(df), "of", len(bt))
hd = sc.add_skill(sc.summarize(df, ["event", "horizon", "model", "run"]), ["event", "horizon", "model", "run"])
saved = pd.read_csv(ROOT / "results" / "scores" / "headline.csv")
m = hd.merge(saved, on=["event", "horizon", "model", "run"], suffixes=("", "_saved"))
log("rows compared:", len(m), "| max |dMAE|:", float((m.mae - m.mae_saved).abs().max()),
    "| max |dCRPS|:", float((m.crps - m.crps_saved).abs().max()), "| saved-only/new-only rows:", len(saved) - len(m), len(hd) - len(m))
hd.to_csv(TAB / "02_headline_recomputed.csv", index=False)

# ---- 3. headline patterns
log("\n== 3. HEADLINE (CRPS skill vs climatology; + = beats) ==")
for e in ["E2015", "NEUTRAL"]:
    p = hd[hd.event == e].assign(mr=lambda d: d.model + "/" + d.run).pivot(index="mr", columns="horizon", values="crps_skill")
    log(f"{e}\n", p.round(3).to_string())
    pm = hd[hd.event == e].assign(mr=lambda d: d.model + "/" + d.run).pivot(index="mr", columns="horizon", values="mae_skill")
    log(f"{e} MAE skill\n", pm.round(3).to_string())

# ONI effect: oni - none, within model
log("\nONI effect (CRPS skill with ONI minus without), by model/horizon:")
oe = hd[hd.model != "climatology"].pivot_table(index=["event", "model", "horizon"], columns="run", values="crps_skill")
oe["oni_minus_none"] = oe.get("oni") - oe.get("none")
oe = oe.dropna(subset=["oni_minus_none"])
oe.to_csv(TAB / "03_oni_effect.csv")
log(oe.round(3).unstack("horizon")["oni_minus_none"].to_string())

# Detection at alarm 0.5 is degenerate for climatology; add base rate + alarm at 0.3
log("\nBase rate of SPI<=-1 among scored targets:")
base = df.groupby(["event", "horizon"]).is_drought.mean().round(3)
log(base.unstack().to_string())
det = []
for thr in (0.5, 0.3, 0.2):
    for k, g in df.groupby(["event", "horizon", "model", "run"]):
        d = sc.detection(g, thr)
        det.append(dict(zip(["event", "horizon", "model", "run"], k)) | d.to_dict() | {"alarm_prob": thr})
det = pd.DataFrame(det)
det.to_csv(TAB / "04_detection_by_alarm_threshold.csv", index=False)
d2 = det[(det.event == "E2015") & (det.horizon == 3)].assign(mr=lambda d: d.model + "/" + d.run)
log("E2015 h=3 detection (hit, false alarm, Peirce) by alarm threshold:\n",
    d2.pivot(index="mr", columns="alarm_prob", values="peirce").round(2).to_string())
log("E2015 h=1 Peirce by alarm threshold:\n",
    det[(det.event == "E2015") & (det.horizon == 1)].assign(mr=lambda d: d.model + "/" + d.run)
    .pivot(index="mr", columns="alarm_prob", values="peirce").round(2).to_string())
log("hit rate/false alarm at 0.5, all models, E2015 h=1..3 (n_events=%s):" % df[df.event == "E2015"].groupby("horizon").is_drought.sum().to_dict())

# Bias (mean error) and spread-skill/calibration
df["err"] = df.obs - df["q0.5"]
bias = df.groupby(["event", "model", "run", "horizon"]).err.mean().unstack("horizon").round(2)
bias.to_csv(TAB / "05_bias.csv")
log("\nMean error obs - median (positive = forecast too dry) E2015:\n", bias.loc["E2015"].to_string())
cov = {}
for lo, hi in (("q0.1", "q0.9"), ("q0.3", "q0.7")):
    cov[f"{lo}-{hi}"] = df.assign(inn=(df.obs >= df[lo]) & (df.obs <= df[hi])).groupby(["event", "model", "run"]).inn.mean()
cov = pd.DataFrame(cov).round(2)
cov.to_csv(TAB / "06_interval_coverage.csv")
log("empirical coverage of 80% (nominal .80) and 40% (nominal .40) intervals:\n", cov.to_string())

# ---- 4. where does skill come from: per region, per origin
log("\n== 4. PER REGION / ORIGIN (E2015) ==")
br = sc.add_skill(sc.summarize(df, ["event", "region", "horizon", "model", "run"]), ["event", "region", "horizon", "model", "run"])
br.to_csv(TAB / "07_by_region_recomputed.csv", index=False)
pr = br[(br.event == "E2015") & (br.run == "none") & (br.horizon == 2)].pivot(index="region", columns="model", values="crps_skill")
log("E2015 h=2 CRPS skill by region (univariate):\n", pr.round(2).to_string())
log("share of regions where model beats climatology (E2015, CRPS, none):\n",
    br[(br.event == "E2015") & (br.run == "none") & (br.model != "climatology")]
    .assign(win=lambda d: d.crps_skill > 0).groupby(["model", "horizon"]).win.mean().unstack().round(2).to_string())
df["origin_m"] = df.origin
po = df[(df.event == "E2015") & (df.model.isin(["climatology", "persistence", "lightgbm", "chronos2", "timesfm"])) & (df.run == "none")]
po = po.groupby(["origin_m", "model"]).crps.mean().unstack()
po.to_csv(TAB / "08_crps_by_origin_E2015.csv")
log("CRPS by origin month, E2015 univariate:\n", po.round(2).to_string())

fig, axes = plt.subplots(1, 2, figsize=(13, 4), sharey=True)
for ax, e in zip(axes, ["E2015", "NEUTRAL"]):
    p = hd[(hd.event == e) & (hd.model != "climatology")].assign(mr=lambda d: d.model + "/" + d.run).pivot(index="mr", columns="horizon", values="crps_skill")
    im = ax.imshow(p.values, cmap="RdBu", vmin=-.5, vmax=.5, aspect="auto")
    ax.set_xticks(range(3)); ax.set_xticklabels(p.columns)
    ax.set_yticks(range(len(p))); ax.set_yticklabels(p.index, fontsize=7)
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            ax.text(j, i, f"{p.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    ax.set_title(f"{e}: CRPS skill vs climatology"); ax.set_xlabel("horizon (months)")
fig.colorbar(im, ax=axes)
plt.savefig(FIG / "01_crps_skill_heatmap.png", dpi=130, bbox_inches="tight"); plt.close()

# Persistence of SPI-3 explains short-horizon skill: autocorrelation at lag h (descriptive, E2015 reference)
from spi import reference_for, spi  # noqa: E402
S = pd.DataFrame({c: spi(g.set_index("month").precip_mm, 3, *reference_for("2015-07"))
                  for c, g in mon.groupby("region")})
ac = pd.DataFrame({h: [S[c].loc["1985":"2014"].autocorr(h) for c in S] for h in (1, 2, 3)}, index=S.columns)
ac.to_csv(TAB / "09_spi3_autocorr_1985_2014.csv")
log("\nSPI-3 autocorrelation (1985-2014, ref window): mean by lag", ac.mean().round(2).to_dict())

# ---- 5. live forecast sanity
log("\n== 5. LIVE FORECAST (DRY RUN) ==")
lv = pd.read_csv(ROOT / "results" / "live_forecast_2026-10.DRYRUN.csv")
log("rows", len(lv), "| regions", lv.region.nunique(), "| models/runs", sorted(set(zip(lv.model, lv.run))),
    "| targets", sorted(lv.target_month.unique()), "| data_through", lv.data_through.unique())
lvq = lv[[c for c in QCOLS]].to_numpy(float)
log("NaN:", int(np.isnan(lvq).sum()), "| crossing rows:", int((np.diff(lvq, axis=1) < -1e-9).any(axis=1).sum()))
lp = pd.read_parquet(ROOT / "results" / "forecasts" / "chronos2_LIVE_none.parquet")
log("live parquet cols:", list(lp.columns)[:8], "| csv identical medians to parquet (chronos2 none):",
    bool(np.allclose(lv[(lv.model == "chronos2") & (lv.run == "none")].sort_values(["region", "horizon"])["q0.5"].values,
                     lp.sort_values(["region", "horizon"])["q0.5"].values)) if len(lp) == len(lv[(lv.model == "chronos2") & (lv.run == "none")]) else "n/a")
log("check: first live row shows chronos2 univariate CAR Nov-2026 median +1.53 while ONI is +2.46 -> see below")
lvs = lv.assign(mr=lambda d: d.model + "/" + d.run)
med = lvs.pivot_table(index="region", columns=["mr", "horizon"], values="q0.5")
med.to_csv(TAB / "10_live_median_by_region.csv")
log("live median SPI-3 by model/run, mean over regions, by horizon:\n",
    lvs.groupby(["mr", "horizon"])["q0.5"].mean().unstack().round(2).to_string())
log("live P(SPI<=-1) (CSV column p_drought), mean over regions:\n",
    lvs.groupby(["mr", "horizon"]).p_drought.mean().unstack().round(2).to_string())
log("regions with P>=0.5 by model/run/horizon:\n",
    lvs.assign(a=lvs.p_drought >= .5).groupby(["mr", "horizon"]).a.sum().unstack().to_string())
# observed SPI-3 for recent months with ONI context (the observed truth leading into the forecast)
Sl = pd.DataFrame({c: spi(g.set_index("month").precip_mm, 3, *reference_for("2015-07"))
                   for c, g in mon.groupby("region")})
log("observed SPI-3 (E2015 ref), last 6 months, mean over regions:", Sl.loc["2026-05":"2026-10"].mean(axis=1).round(2).to_dict())
log("observed SPI-3 2026-10 by region:", Sl.loc["2026-10"].round(2).to_dict())
# compare with climatological ONI analogues: composites of SPI-3 in Nov-Jan after Sep ONI>=1.5
oni = mon.groupby("month").oni.first()
yrs = [y for y in range(1950, 2026) if oni.get(f"{y}-09", np.nan) >= 1.5]
log("analogue years with Sep ONI >= 1.5:", yrs)
an = []
for y in yrs:
    for h, mth in zip((1, 2, 3), (f"{y}-11", f"{y}-12", f"{y+1}-01")):
        an.append(dict(year=y, horizon=h, mean_spi3=Sl.loc[mth].mean()))
an = pd.DataFrame(an).pivot(index="year", columns="horizon", values="mean_spi3")
an.to_csv(TAB / "11_analogue_spi3.csv")
log("regional-mean SPI-3 (E2015 ref) in analogue years at Nov/Dec/Jan (descriptive; 1950-78 ERA5 suspect):\n", an.round(2).to_string())

(OUT / "outputs_log.txt").write_text("\n".join(LOG))
