"""Build paper figures and LaTeX tables from the real result files. Re-run after any new scoring run.

    .venv/bin/python paper/make_paper_assets.py

Reads : results/scores/headline.csv, by_region.csv           (E2015, NEUTRAL)
        results/scores/bootstrap_{E2015,E1997}_block3.csv  (ROC AUC with 95% intervals)
        results/scores_E1997/headline.csv, by_region.csv     (E1997)
        results/scores_extra/pooled_skill_E2015_E1997.csv, oni_effect_E2015_E1997.csv,
                             oni_effect_by_region_E2015_E1997.csv, calibration_summary_E2015_E1997.csv,
                             psa_association.csv
        results/forecasts/*.parquet (reliability figure), data/processed/psa_region_rainfed_share.csv, config/regions.yaml
Writes: paper/figures/*.pdf, paper/tab_*.tex, paper/numbers.txt (values quoted in the text)
Nothing here invents a number: every cell comes from a file above.
"""
import glob
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "paper"
X = ROOT / "results" / "scores_extra"
(P / "figures").mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))

head = pd.concat([pd.read_csv(ROOT / "results/scores/headline.csv"),
                  pd.read_csv(ROOT / "results/scores_E1997/headline.csv")], ignore_index=True)
reg = pd.concat([pd.read_csv(ROOT / "results/scores/by_region.csv"),
                 pd.read_csv(ROOT / "results/scores_E1997/by_region.csv")], ignore_index=True)
pooled = pd.read_csv(X / "pooled_skill_E2015_E1997.csv")
oni = pd.read_csv(X / "oni_effect_E2015_E1997.csv")
oni_reg = pd.read_csv(X / "oni_effect_by_region_E2015_E1997.csv")
cal = pd.read_csv(X / "calibration_summary_E2015_E1997.csv")
psa = pd.read_csv(X / "psa_association.csv")
share = pd.read_csv(ROOT / "data/processed/psa_region_rainfed_share.csv").set_index("region")["rainfed_share"]
regions = yaml.safe_load((ROOT / "config/regions.yaml").read_text())["regions"]

NAMES = {"climatology": "Climatology", "persistence": "Persistence", "lightgbm": "LightGBM",
         "random_forest": "Random forest", "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5",
         "timestral": "Timestral"}
ORDER = ["persistence", "lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
SPI_MODELS = ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
COL = {"persistence": "#7f7f7f", "lightgbm": "#0072B2", "random_forest": "#56B4E9",
       "chronos2": "#D55E00", "timesfm": "#009E73", "timestral": "#CC79A7"}
EV = {"E2015": "2015–16 El Niño", "E1997": "1997–98 El Niño", "NEUTRAL": "Neutral 2012–13"}
n_reg = reg["region"].nunique()

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "serif"})

# ---------- Fig 1: CRPS skill vs horizon ----------
events3 = ["E2015", "E1997", "NEUTRAL"]
fig, axes = plt.subplots(3, 2, figsize=(7.2, 6.0), sharex=True, sharey=True)
for i, ev in enumerate(events3):
    for j, run in enumerate(["none", "oni"]):
        ax = axes[i, j]
        for m in ORDER:
            if m == "persistence" and run == "oni":
                continue
            d = head[(head.event == ev) & (head.model == m) & (head.run == run)].sort_values("horizon")
            ax.plot(d["horizon"], d["crps_skill"], marker="o", ms=3.5, lw=1.4, color=COL[m], label=NAMES[m])
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks([1, 2, 3])
        ax.set_title(f"{EV[ev]}, " + ("SPI only" if run == "none" else "SPI + ONI"), fontsize=8)
        if j == 0:
            ax.set_ylabel("CRPS skill vs climatology")
        if i == 2:
            ax.set_xlabel("Horizon (months)")
axes[0, 0].legend(fontsize=6.5, frameon=False, ncol=2, loc="lower left")
fig.tight_layout()
fig.savefig(P / "figures/fig_skill_horizon.pdf")
plt.close(fig)

# ---------- Fig 2: region heat map, E2015 and E1997 (SPI only) ----------
order_regions = sorted(reg["region"].unique())
fig, axes = plt.subplots(2, 3, figsize=(7.2, 6.2), sharey=True, gridspec_kw={"hspace": 0.18})
for i, ev in enumerate(["E2015", "E1997"]):
    for ax, h in zip(axes[i], [1, 2, 3]):
        d = reg[(reg.event == ev) & (reg.horizon == h) & (reg.run == "none") & reg.model.isin(ORDER[1:])]
        piv = d.pivot(index="region", columns="model", values="crps_skill").reindex(index=order_regions, columns=ORDER[1:])
        im = ax.imshow(piv.values, cmap="RdBu", vmin=-0.6, vmax=0.6, aspect="auto")
        ax.set_xticks(range(len(piv.columns)))
        if i == 1:
            ax.set_xticklabels([NAMES[c] for c in piv.columns], rotation=60, ha="right", fontsize=6)
        else:
            ax.set_xticklabels([])
        ax.set_title(f"{EV[ev]}, {h} mo", fontsize=7.5)
        for (r, c), v in np.ndenumerate(piv.values):
            ax.text(c, r, f"{v:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5)
    axes[i, 0].set_yticks(range(len(order_regions)))
    axes[i, 0].set_yticklabels(order_regions, fontsize=6.5)
fig.colorbar(im, ax=axes, shrink=0.7, label="CRPS skill vs climatology")
fig.savefig(P / "figures/fig_region_heatmap.pdf", bbox_inches="tight")
plt.close(fig)

# ---------- Fig 3: reliability (pooled El Nino events) ----------
import calibration as cb  # noqa: E402
fpaths = sorted(glob.glob(str(ROOT / "results/forecasts/*_E2015_*.parquet")) + glob.glob(str(ROOT / "results/forecasts/*_E1997_*.parquet"))
                + [str(ROOT / "results/forecasts/baselines_ml_E2015.parquet"), str(ROOT / "results/forecasts/baselines_ml_E1997.parquet")])
cb.plot_reliability(cb.load(fpaths), P / "figures/fig_reliability.pdf", horizons=(1, 3))


# ---------- tables ----------
def fmt(v, d=2):
    if pd.isna(v):
        return "--"
    if round(v, d) == 0:
        v = 0.0                                  # avoid "-0.00"
    return f"{v:.{d}f}".replace("-", "$-$")


def est_ci(e, lo, hi):
    return f"{fmt(e)} [{fmt(lo)}, {fmt(hi)}]"


def write(name, caption, label, colspec, header_rows, body_rows, wide=False, note=None, scale=True):
    env = "table*" if wide else "table"
    out = [rf"\begin{{{env}}}[t]", rf"\caption{{{caption}}}", rf"\label{{{label}}}", r"\centering\small",
           r"\renewcommand{\arraystretch}{1.1}"]
    if scale:
        out.append(r"\begin{adjustbox}{max width=\textwidth}" if wide else r"\begin{adjustbox}{max width=\columnwidth}")
    out.append(rf"\begin{{tabular}}{{{colspec}}}")
    out.append(r"\hline")
    out += header_rows + body_rows
    out.append(r"\end{tabular}" + (r"\end{adjustbox}" if scale else ""))
    if note:
        out.append(r"\par\smallskip{\footnotesize " + note + "}")
    out.append(rf"\end{{{env}}}")
    (P / f"{name}.tex").write_text("\n".join(out) + "\n")


MR = [(m, run, rn) for m in ORDER for run, rn in [("none", "SPI"), ("oni", "+ONI")]
      if not (m == "persistence" and run == "oni")]

# per-event skill (point estimates), three events
body = []
for m, run, rn in MR:
    cells = []
    for ev in events3:
        for h in [1, 2, 3]:
            v = head[(head.event == ev) & (head.horizon == h) & (head.model == m) & (head.run == run)]["crps_skill"]
            cells.append(fmt(v.iloc[0]) if len(v) else "--")
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
write("tab_skill", "CRPS Skill Relative to Climatology, by Event and Horizon (Positive Means Better)", "tab:skill",
      "|l|l|ccc|ccc|ccc|",
      [r" & & \multicolumn{3}{c|}{2015--16 El Ni\~no} & \multicolumn{3}{c|}{1997--98 El Ni\~no} & \multicolumn{3}{c|}{Neutral 2012--13} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo \\ \hline"],
      body, wide=True)

# pooled skill with CI
body = []
for m, run, rn in MR:
    cells = []
    for h in [1, 2, 3]:
        r = pooled[(pooled.group == "POOLED") & (pooled.horizon == h) & (pooled.model == m) & (pooled["run"] == run)]
        cells.append(est_ci(r.crps_skill.iloc[0], r.lo.iloc[0], r.hi.iloc[0]))
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
write("tab_pooled", "Pooled CRPS Skill over the Two El Ni\\~no Events (95\\% Block-Bootstrap Interval)", "tab:pooled",
      "|l|l|c|c|c|", [r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo \\ \hline"], body, wide=True,
      note="Origins are resampled in blocks of 3 within each event; skill is 1 minus total CRPS over total climatology CRPS, "
           "so the drier 1997--98 event carries more weight.")

# ONI effect
body = []
for m in SPI_MODELS:
    cells = []
    for h in [2, 3]:
        for g in ["E2015", "E1997", "POOLED"]:
            r = oni[(oni.group == g) & (oni.horizon == h) & (oni.model == m)]
            cells.append(est_ci(r.oni_effect.iloc[0], r.lo.iloc[0], r.hi.iloc[0]))
    body.append(f"{NAMES[m]} & " + " & ".join(cells) + r" \\ \hline")
write("tab_oni", "Effect of ONI on CRPS Skill (Skill with ONI Minus Skill without; Positive Means ONI Helps)", "tab:oni",
      "|l|ccc|ccc|",
      [r" & \multicolumn{3}{c|}{2 months} & \multicolumn{3}{c|}{3 months} \\ \hline",
       r"\textbf{Model} & 2015--16 & 1997--98 & Pooled & 2015--16 & 1997--98 & Pooled \\ \hline"],
      body, wide=True,
      note="Differences are paired (same origins); one-month effects are in the result files. Brackets are 95\\% block-bootstrap intervals. TimesFM receives ONI carried forward, "
           "not as a native covariate.")

# detection, both events
body = []
for m, run, rn in MR:
    cells = []
    for ev in ["E2015", "E1997"]:
        for h in [1, 2, 3]:
            r = head[(head.event == ev) & (head.horizon == h) & (head.model == m) & (head.run == run)]
            cells.append(f"{fmt(r.hit_rate.iloc[0])}/{fmt(r.false_alarm_rate.iloc[0])}" if len(r) else "--")
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
nd = {(ev, h): int(head[(head.event == ev) & (head.horizon == h)]["n_events"].iloc[0]) for ev in ["E2015", "E1997"] for h in [1, 2, 3]}
ntot = int(head[(head.event == "E2015") & (head.horizon == 1)]["n"].iloc[0])
write("tab_detect", "Drought Detection: Hit Rate / False Alarm Rate (SPI $\\le -1$, Alarm at $P\\ge 0.5$)", "tab:detect",
      "|l|l|ccc|ccc|",
      [r" & & \multicolumn{3}{c|}{2015--16 El Ni\~no} & \multicolumn{3}{c|}{1997--98 El Ni\~no} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo \\ \hline"],
      body, wide=True,
      note=f"Observed droughts of {ntot} forecasts per cell: 2015--16 {nd[('E2015',1)]}, {nd[('E2015',2)]}, {nd[('E2015',3)]}; "
           f"1997--98 {nd[('E1997',1)]}, {nd[('E1997',2)]}, {nd[('E1997',3)]} at 1, 2, 3 months. Peirce score = hit rate minus false alarm rate.")

# ROC AUC (threshold-free discrimination), both events, with 95% block-bootstrap intervals
boot = pd.concat([pd.read_csv(ROOT / f"results/scores/bootstrap_{ev}_block3.csv") for ev in ["E2015", "E1997"]],
                 ignore_index=True)
body = []
for m, run, rn in MR:
    cells = []
    for ev in ["E2015", "E1997"]:
        for h in [1, 2, 3]:
            r = boot[(boot.event == ev) & (boot.horizon == h) & (boot.model == m) & (boot["run"] == run)]
            c = est_ci(r.auc.iloc[0], r.auc_lo.iloc[0], r.auc_hi.iloc[0]) if len(r) else "--"
            cells.append(rf"\textbf{{{c}}}" if len(r) and r.auc_lo.iloc[0] > 0.5 else c)
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
clim_auc = [fmt(head[(head.event == ev) & (head.horizon == h) & (head.model == "climatology")]["auc"].iloc[0])
            for ev in ["E2015", "E1997"] for h in [1, 2, 3]]
body.append("Climatology & -- & " + " & ".join(clim_auc) + r" \\ \hline")
write("tab_auc", "ROC AUC of the Forecast Drought Probability $P(\\text{SPI}\\le -1)$ (95\\% Block-Bootstrap Interval)", "tab:auc",
      "|l|l|ccc|ccc|",
      [r" & & \multicolumn{3}{c|}{2015--16 El Ni\~no} & \multicolumn{3}{c|}{1997--98 El Ni\~no} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & 1 mo & 2 mo & 3 mo & 1 mo & 2 mo & 3 mo \\ \hline"],
      body, wide=True,
      note="0.5 means no discrimination and 1 means every drought case got a higher probability than every non-drought case. "
           "Bold: interval entirely above 0.5. Climatology is a point value; its probabilities vary only slightly by region and "
           "calendar month, so its AUC is not exactly 0.5.")

# calibration at 3 months
body = []
for m, run, rn in MR:
    cells = []
    for ev in ["E2015", "E1997"]:
        r = cal[(cal.event == ev) & (cal.horizon == 3) & (cal.model == m) & (cal["run"] == run)].iloc[0]
        cells += [fmt(r.mean_p), fmt(r.brier_skill)]
    body.append(f"{NAMES[m]} & {rn} & " + " & ".join(cells) + r" \\ \hline")
of = {ev: cal[(cal.event == ev) & (cal.horizon == 3)]["obs_freq"].iloc[0] for ev in ["E2015", "E1997"]}
write("tab_calib", "Mean Forecast Drought Probability and Brier Skill at 3 Months", "tab:calib",
      "|l|l|cc|cc|",
      [r" & & \multicolumn{2}{c|}{2015--16} & \multicolumn{2}{c|}{1997--98} \\ \hline",
       r"\textbf{Model} & \textbf{Run} & Mean $P$ & BSS & Mean $P$ & BSS \\ \hline"],
      body,
      note=f"Mean $P$ = average forecast $P(\\mathrm{{SPI}}\\le -1)$; observed drought frequency was {of['E2015']:.2f} in 2015--16 and "
           f"{of['E1997']:.2f} in 1997--98. BSS = Brier skill vs climatology (positive is better).")

# PSA association
LAB = {"PRIMARY: D ~ SPI_lag1, region x quarter FE": "Primary (previous-quarter SPI-3)",
       "rob: D ~ SPI_concurrent": "Same-quarter SPI-3",
       "rob: D ~ SPI_lag1 + year FE": "Primary + year effects",
       "rob: D ~ SPI_lag1, from 1990": "Primary, from 1990",
       "rob: D ~ SPI_lag1, excl. 1998": "Primary, excluding 1998",
       "rob: D ~ SPI_lag1, excl. 1998 & 2010": "Primary, excl. 1998 and 2010",
       "rob: rainfed alone ~ SPI_lag1": "Rainfed alone",
       "rob: irrigated alone ~ SPI_lag1": "Irrigated alone"}
body = []
for _, r in psa.iterrows():
    ci_ = f"[{fmt(r.boot_lo)}, {fmt(r.boot_hi)}]" if pd.notna(r.get("boot_lo")) else "--"
    body.append(f"{LAB[r.spec]} & {fmt(r.coef, 3)} & {fmt(r.se_year, 3)} & {fmt(r.se_region, 3)} & {ci_} & {int(r.n)} \\\\ \\hline")
write("tab_psa", "Palay Production Response to Rainfall Anomaly (Association Only)", "tab:psa",
      "|l|c|c|c|c|c|",
      [r"\textbf{Specification} & Coef. & SE (year) & SE (region) & Boot. 95\% CI & $n$ \\ \hline"],
      body, wide=True,
      note="Rows 1--6: dependent variable is the year-on-year change in log rainfed production minus that of irrigated production, "
           "same region and quarter; the coefficient is per unit of SPI-3 (positive: rainfed falls more when dry). Region-by-quarter fixed effects. "
           "The last two rows use each ecosystem's own change. SE clustered by year or by region.")

# PSA decomposition into yield and area harvested (secondary; results/scores_extra/psa_yield_association.csv)
dec = pd.read_csv(X / "psa_yield_association.csv")
LAB2 = {"DECOMP: D (production) ~ SPI_lag1, same sample as yield/area": "Production gap (as Table~\\ref{tab:psa}, same sample)",
        "DECOMP: D_yield ~ SPI_lag1": "Yield gap",
        "DECOMP: D_area ~ SPI_lag1": "Area harvested gap",
        "DECOMP: rainfed yield alone ~ SPI_lag1": "Rainfed yield alone",
        "DECOMP: irrigated yield alone ~ SPI_lag1": "Irrigated yield alone",
        "DECOMP: rainfed area alone ~ SPI_lag1": "Rainfed area alone",
        "DECOMP: irrigated area alone ~ SPI_lag1": "Irrigated area alone",
        "DECOMP rob: D_yield ~ SPI_concurrent": "Yield gap, same-quarter SPI-3",
        "DECOMP rob: D_yield ~ SPI_lag1 + year FE": "Yield gap + year effects",
        "DECOMP rob: D_yield ~ SPI_lag1, excl. 1998": "Yield gap, excluding 1998"}
body = []
for _, r in dec.iterrows():
    ci_ = f"[{fmt(r.boot_lo)}, {fmt(r.boot_hi)}]" if pd.notna(r.get("boot_lo")) else "--"
    body.append(f"{LAB2[r.spec]} & {fmt(r.coef, 3)} & {fmt(r.se_year, 3)} & {fmt(r.se_region, 3)} & {ci_} & {int(r.n)} \\\\ \\hline")
write("tab_psa_decomp", "Rainfed-Minus-Irrigated Palay Response Split into Yield and Area Harvested (Association Only)", "tab:psa_decomp",
      "|l|c|c|c|c|c|",
      [r"\textbf{Outcome} & Coef. & SE (year) & SE (region) & Boot. 95\% CI & $n$ \\ \hline"],
      body, wide=True,
      note="Same design as Table~\\ref{tab:psa}: year-on-year change in log (rainfed minus irrigated), regressed on the previous-quarter SPI-3, "
           "region-by-quarter fixed effects (positive: rainfed falls more when dry). Yield is production divided by area harvested, "
           "summed over provinces that report both. Production $\\approx$ area $\\times$ yield, so the first row is approximately the sum of the next two. "
           "Rows 4--7 use each ecosystem's own change.")

# region points table
rows = [r"\begin{table}[t]", r"\caption{Sample Points per Region and Rainfed Share of Palay Production (2021--2025 Mean)}",
        r"\label{tab:regions}", r"\centering\small", r"\renewcommand{\arraystretch}{1.05}", r"\begin{tabular}{|l|c|c|c|}", r"\hline",
        r"\textbf{Region} & \textbf{Points} & \textbf{Rainfed share} & \textbf{In results} \\ \hline"]
in_res = set(reg["region"].unique())
for code, info in regions.items():
    s = f"{100*share[code]:.1f}\\%" if code in share.index else "n/a"
    rows.append(f"{code} & {len(info['points'])} & {s} & " + ("yes" if code in in_res else "pending") + r" \\ \hline")
rows += [r"\end{tabular}", r"\end{table}"]
(P / "tab_regions.tex").write_text("\n".join(rows) + "\n")

# ---------- numbers quoted in text ----------
out = [f"regions in results: {n_reg} {sorted(in_res)}"]
for ev in events3:
    for h in [1, 2, 3]:
        d = head[(head.event == ev) & (head.horizon == h) & (head.run == "none")]
        uni = d[d.model.isin(SPI_MODELS)]
        out.append(f"{ev} h{h}: n_events={int(d.n_events.iloc[0])}  SPI-only skill range "
                   f"{uni.crps_skill.min():.2f}..{uni.crps_skill.max():.2f}; persistence {d[d.model=='persistence'].crps_skill.iloc[0]:.2f}; "
                   f"clim crps {d[d.model=='climatology'].crps.iloc[0]:.3f}")

for ev in ["E2015", "E1997"]:
    for h in [1, 2, 3]:
        d = boot[(boot.event == ev) & (boot.horizon == h)]
        uni, wo = d[d.model.isin(SPI_MODELS) & (d.run == "none")], d[d.run == "oni"]
        out.append(f"{ev} h{h} AUC: SPI-only {uni.auc.min():.2f}..{uni.auc.max():.2f}; +ONI {wo.auc.min():.2f}..{wo.auc.max():.2f}; "
                   f"persistence {d[d.model=='persistence'].auc.iloc[0]:.2f}; climatology "
                   f"{head[(head.event==ev)&(head.horizon==h)&(head.model=='climatology')].auc.iloc[0]:.2f}; "
                   f"lo>0.5: {', '.join(d[d.auc_lo>0.5].model + '/' + d[d.auc_lo>0.5].run) or 'none'}; "
                   f"AUC-clim lo>0: {', '.join(d[d.auc_minus_clim_lo>0].model + '/' + d[d.auc_minus_clim_lo>0].run) or 'none'}; "
                   f"hi<0: {', '.join(d[d.auc_minus_clim_hi<0].model + '/' + d[d.auc_minus_clim_hi<0].run) or 'none'}")

# regional consistency across the two El Nino events (SPI-only, mean over the five non-baseline models)
rr = reg[(reg.run == "none") & reg.model.isin(SPI_MODELS) & reg.event.isin(["E2015", "E1997"])]
rx = rr.groupby(["event", "horizon", "region"]).crps_skill.mean().unstack("event")
for h in [1, 2, 3]:
    d = rx.loc[h]
    rho = spearmanr(d.E2015, d.E1997)[0]
    both = int(((d.E2015 > 0) & (d.E1997 > 0)).sum())
    top = ", ".join(d.assign(m=d.mean(axis=1)).sort_values("m", ascending=False).index[:3])
    out.append(f"regional h{h}: Spearman(E2015,E1997)={rho:.2f}; regions>0 E2015={int((d.E2015>0).sum())}, "
               f"E1997={int((d.E1997>0).sum())}, both={both}; top3 by mean: {top}")
# exposure vs skill: does skill concentrate in high-rainfed-share regions?
for h in [1, 2, 3]:
    d = rx.loc[h].mean(axis=1)
    sh = share.reindex(d.index).dropna()
    out.append(f"rainfed share vs mean skill h{h}: Spearman={spearmanr(sh, d.loc[sh.index])[0]:.2f} (n={len(sh)})")
(P / "numbers.txt").write_text("\n".join(out))
print("\n".join(out))
