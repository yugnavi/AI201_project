"""Rainfed vs irrigated palay response to rainfall anomalies: an ASSOCIATION check, not a causal estimate.

Usage:
    python src/psa_association.py [--out results/scores_extra] [--reps 2000]

Question (CLAUDE.md section 9): when a region-quarter is anomalously dry, does rainfed palay production fall
more than irrigated palay production in the same region-quarter?

PRIMARY SPECIFICATION (fixed here, in the code, before any estimate was looked at)
  D[r,q,y] = dlog(rainfed[r,q,y]) - dlog(irrigated[r,q,y]),   dlog(x[y]) = log x[y] - log x[y-1]   (year on year, same quarter)
  D[r,q,y] = a[r,q] + g * SPI3_lag1[r,q,y] + e
  - a[r,q]: region x quarter fixed effects (absorbs level differences and seasonal growth-rate gaps)
  - SPI3_lag1: SPI-3 of the calendar quarter BEFORE the harvest quarter (the growing season, a proxy; PSA reports by
    harvest quarter, no planting dates)
  - g > 0 means rainfed production falls MORE than irrigated when the preceding quarter is dry
  - differencing rainfed against irrigated in the same region-quarter-year removes shocks common to both
    (typhoons, prices, policy, reporting changes); year-on-year differencing removes slow trends
  - SEs clustered by year (droughts hit many regions at once) -- primary; by region also reported; and a
    pairs-cluster bootstrap over years (percentile CI).
DECOMPOSITION (secondary, specified here before any yield estimate was looked at; needs data/raw/psa/palay_area.csv)
  Same design and same SPI3_lag1 regressor, different outcomes, from the matched region aggregates
  (src/build_psa_regions.py):
    D_yield = dlog(rainfed yield) - dlog(irrigated yield)      (t/ha: production / area over matched provinces)
    D_area  = dlog(rainfed area)  - dlog(irrigated area)       (ha harvested)
  Production = area x yield, so D is approximately D_area + D_yield: the split says whether a rainfed shortfall in dry
  seasons comes through lower yield (crop water stress) or less area harvested (failed/abandoned/unplanted fields).
  Reported separately for each ecosystem as well. Written to results/scores_extra/psa_yield_association.csv; the primary
  table and psa_association.csv are NOT changed by this block.
ROBUSTNESS (reported, not selected on): SPI3 of the harvest quarter itself; adding year fixed effects; sample from
  1990; each ecosystem separately.
SPI here uses a FIXED 1991-2020 reference. This is a descriptive association over the whole record, NOT a forecast, so
the forecast-leakage rule (reference = 30 years before the event window) does not apply; do not reuse these SPI
values as forecast inputs or targets.

Limits to state: PSA is by harvest quarter; the primary spec mixes area and yield (the decomposition separates them);
irrigated and rainfed shares are reported by the statistics office and may be revised; 16 regions (NCR has no palay);
SPI3 from ERA5 at 1-3 points per region; association only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import CFG, ROOT  # noqa: E402
from spi import spi  # noqa: E402

REF = ("1991-01", "2020-12")


def quarterly_spi() -> pd.DataFrame:
    m = pd.read_csv(ROOT / "data" / "processed" / "region_monthly.csv")
    rows = []
    for reg, g in m.groupby("region"):
        s = pd.Series(g["precip_mm"].to_numpy(float), index=pd.PeriodIndex(g["month"], freq="M")).sort_index()
        z = spi(s, scale=3, ref_start=REF[0], ref_end=REF[1])
        for qn, mo in ((1, 3), (2, 6), (3, 9), (4, 12)):
            for p, v in z.items():
                if p.month == mo:
                    rows.append((reg, p.year, qn, float(v)))
    d = pd.DataFrame(rows, columns=["region", "year", "quarter", "spi_q"])
    d["_t"] = d["year"] * 4 + d["quarter"]
    prev = d[["region", "_t", "spi_q"]].assign(_t=lambda x: x["_t"] + 1).rename(columns={"spi_q": "spi_lag1"})
    d = d.merge(prev, on=["region", "_t"], how="left")
    return d.drop(columns="_t")


def build() -> pd.DataFrame:
    q = pd.read_csv(ROOT / "data" / "processed" / "psa_region_quarterly.csv")
    q = q.sort_values(["region", "quarter", "year"])
    for c in ("irrigated_mt", "rainfed_mt"):
        q[c] = q[c].where(q[c] > 0)
        q["dl_" + c.split("_")[0]] = np.log(q[c]).groupby([q["region"], q["quarter"]]).diff()
        # only consecutive years
    q["gap"] = q.groupby(["region", "quarter"])["year"].diff()
    for c in ("dl_irrigated", "dl_rainfed"):
        q.loc[q["gap"] != 1, c] = np.nan
    q["D"] = q["dl_rainfed"] - q["dl_irrigated"]
    if "rainfed_yield_tha" in q.columns:
        for src, name in (("irrigated_yield_tha", "dly_irrigated"), ("rainfed_yield_tha", "dly_rainfed"),
                          ("irrigated_ha", "dla_irrigated"), ("rainfed_ha", "dla_rainfed")):
            v = q[src].where(q[src] > 0)
            q[name] = np.log(v).groupby([q["region"], q["quarter"]]).diff()
            q.loc[q["gap"] != 1, name] = np.nan
        q["D_yield"] = q["dly_rainfed"] - q["dly_irrigated"]
        q["D_area"] = q["dla_rainfed"] - q["dla_irrigated"]
    return q.merge(quarterly_spi(), on=["region", "year", "quarter"], how="left")


def ols_cluster(y, x, fe_cols: list[pd.Series], cluster: pd.Series) -> dict:
    """OLS of y on x (one regressor) + dummies for each fe series; CR1 cluster-robust SE for the x coefficient."""
    y = np.asarray(y, float)
    cols = [np.asarray(x, float)[:, None]]
    for fe in fe_cols:
        cols.append(pd.get_dummies(fe.reset_index(drop=True), drop_first=False).to_numpy(float))
    X = np.hstack(cols)
    # drop collinear columns (full set of dummies per FE)
    keep = [0]
    Q = X[:, [0]]
    for j in range(1, X.shape[1]):
        cand = np.hstack([Q, X[:, [j]]])
        if np.linalg.matrix_rank(cand) > Q.shape[1]:
            Q = cand
            keep.append(j)
    X = X[:, keep]
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    cl = cluster.reset_index(drop=True)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for _, idx in cl.groupby(cl).groups.items():
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    G, n, k = cl.nunique(), len(y), X.shape[1]
    c = (G / (G - 1)) * ((n - 1) / (n - k))
    V = c * XtX_inv @ meat @ XtX_inv
    se = float(np.sqrt(V[0, 0]))
    return {"coef": float(b[0]), "se": se, "t": float(b[0] / se), "n": n, "clusters": int(G)}


def fit(d: pd.DataFrame, ycol: str, xcol: str, year_fe: bool = False) -> dict:
    d = d.dropna(subset=[ycol, xcol]).reset_index(drop=True)
    rq = d["region"] + "_" + d["quarter"].astype(str)
    fes = [rq] + ([d["year"].astype(str)] if year_fe else [])
    by_year = ols_cluster(d[ycol], d[xcol], fes, d["year"])
    by_reg = ols_cluster(d[ycol], d[xcol], fes, d["region"])
    return {"coef": by_year["coef"], "se_year": by_year["se"], "se_region": by_reg["se"],
            "n": by_year["n"], "years": by_year["clusters"]}


def year_bootstrap(d: pd.DataFrame, ycol: str, xcol: str, reps: int, seed: int) -> tuple[float, float, float]:
    d = d.dropna(subset=[ycol, xcol]).reset_index(drop=True)
    d["_rq"] = d["region"] + "_" + d["quarter"].astype(str)
    years = np.array(sorted(d["year"].unique()))
    by_year = {y: g for y, g in d.groupby("year")}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(reps):
        pick = rng.choice(years, size=len(years), replace=True)
        b = pd.concat([by_year[y] for y in pick], ignore_index=True)
        yy = b[ycol] - b.groupby("_rq")[ycol].transform("mean")
        xx = b[xcol] - b.groupby("_rq")[xcol].transform("mean")
        den = float((xx ** 2).sum())
        if den > 0:
            out.append(float((xx * yy).sum() / den))
    out = np.array(out)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), float(np.mean(out > 0))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "results" / "scores_extra"))
    ap.add_argument("--reps", type=int, default=2000)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d = build()
    seed = CFG["seed"]
    rows = []

    def add(name, sub, y, x, year_fe=False, boot=False):
        r = fit(sub, y, x, year_fe)
        r.update({"spec": name, "y": y, "x": x})
        if boot:
            lo, hi, p = year_bootstrap(sub, y, x, a.reps, seed)
            r.update({"boot_lo": lo, "boot_hi": hi, "boot_p_gt0": p})
        rows.append(r)

    add("PRIMARY: D ~ SPI_lag1, region x quarter FE", d, "D", "spi_lag1", boot=True)
    add("rob: D ~ SPI_concurrent", d, "D", "spi_q", boot=True)
    add("rob: D ~ SPI_lag1 + year FE", d, "D", "spi_lag1", year_fe=True)
    add("rob: D ~ SPI_lag1, from 1990", d[d["year"] >= 1990], "D", "spi_lag1")
    add("rob: D ~ SPI_lag1, excl. 1998", d[d["year"] != 1998], "D", "spi_lag1")
    add("rob: D ~ SPI_lag1, excl. 1998 & 2010", d[~d["year"].isin([1998, 2010])], "D", "spi_lag1")
    loo = [fit(d[d["year"] != yv], "D", "spi_lag1")["coef"] for yv in sorted(d["year"].unique())]
    print(f"leave-one-year-out coef range (primary spec): {min(loo):.3f} .. {max(loo):.3f}")
    add("rob: rainfed alone ~ SPI_lag1", d, "dl_rainfed", "spi_lag1", boot=True)
    add("rob: irrigated alone ~ SPI_lag1", d, "dl_irrigated", "spi_lag1", boot=True)
    res = pd.DataFrame(rows)
    res["t_year"] = res["coef"] / res["se_year"]
    res.to_csv(out / "psa_association.csv", index=False)

    # ---- secondary: decomposition of the rainfed-minus-irrigated gap into yield and area (see docstring)
    if "D_yield" in d.columns:
        rows.clear()
        add("DECOMP: D (production) ~ SPI_lag1, same sample as yield/area", d.dropna(subset=["D", "D_yield", "D_area"]),
            "D", "spi_lag1", boot=True)
        add("DECOMP: D_yield ~ SPI_lag1", d, "D_yield", "spi_lag1", boot=True)
        add("DECOMP: D_area ~ SPI_lag1", d, "D_area", "spi_lag1", boot=True)
        add("DECOMP: rainfed yield alone ~ SPI_lag1", d, "dly_rainfed", "spi_lag1", boot=True)
        add("DECOMP: irrigated yield alone ~ SPI_lag1", d, "dly_irrigated", "spi_lag1", boot=True)
        add("DECOMP: rainfed area alone ~ SPI_lag1", d, "dla_rainfed", "spi_lag1", boot=True)
        add("DECOMP: irrigated area alone ~ SPI_lag1", d, "dla_irrigated", "spi_lag1", boot=True)
        add("DECOMP rob: D_yield ~ SPI_concurrent", d, "D_yield", "spi_q", boot=True)
        add("DECOMP rob: D_yield ~ SPI_lag1 + year FE", d, "D_yield", "spi_lag1", year_fe=True)
        add("DECOMP rob: D_yield ~ SPI_lag1, excl. 1998", d[d["year"] != 1998], "D_yield", "spi_lag1")
        dec = pd.DataFrame(rows)
        dec["t_year"] = dec["coef"] / dec["se_year"]
        dec.to_csv(out / "psa_yield_association.csv", index=False)
        dd = d.assign(dry=d["spi_lag1"] <= -1)
        dd.groupby("dry")[["dly_rainfed", "dly_irrigated", "D_yield", "dla_rainfed", "dla_irrigated", "D_area"]].agg(
            ["mean", "count"]).round(3).to_csv(out / "psa_yield_dry_vs_not.csv")
        pd.set_option("display.width", 200)
        print("\nDECOMPOSITION (yield vs area), SPI_lag1 coefficient; positive = rainfed falls more than irrigated when dry")
        print(dec[["spec", "coef", "se_year", "se_region", "t_year", "n", "years", "boot_lo", "boot_hi", "boot_p_gt0"]
                  ].round(3).to_string(index=False))
        print("\nDry (SPI_lag1 <= -1) vs not, mean y/y log change in yield and area\n",
              pd.read_csv(out / "psa_yield_dry_vs_not.csv", header=[0, 1], index_col=0).to_string())
    else:
        print("\nNo yield columns in psa_region_quarterly.csv: run download_psa.py --area and build_psa_regions.py.")

    # descriptive: dry region-quarters (SPI_lag1 <= -1) vs others, and El Nino aftermath years
    d["dry"] = d["spi_lag1"] <= -1
    desc = d.groupby("dry")[["dl_rainfed", "dl_irrigated", "D"]].agg(["mean", "count"]).round(3)
    desc.to_csv(out / "psa_dry_vs_not.csv")
    yr = d[d["year"].isin([1998, 2010, 2016, 2019, 2024])].groupby("year")[["dl_rainfed", "dl_irrigated", "D"]].mean().round(3)
    yr.to_csv(out / "psa_elnino_years.csv")
    allm = d[["dl_rainfed", "dl_irrigated", "D"]].mean().round(3)

    pd.set_option("display.width", 200)
    print(res[["spec", "coef", "se_year", "se_region", "t_year", "n", "years"]
              + [c for c in ("boot_lo", "boot_hi", "boot_p_gt0") if c in res]].round(3).to_string(index=False))
    print("\nDry region-quarters (SPI_lag1 <= -1) vs not: mean y/y log change\n", desc.to_string())
    print("\nEl Nino aftermath years (mean over region-quarters); all-years mean:", allm.to_dict(), "\n", yr.to_string())


if __name__ == "__main__":
    main()
