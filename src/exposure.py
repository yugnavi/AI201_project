"""Exposure table: forecast drought probability x rainfed share of palay production, by region.

Usage:
    python src/exposure.py                       # uses the frozen live forecast if it exists, else the DRYRUN preview
    python src/exposure.py --input results/live_forecast_2026-10.csv

Inputs
- live forecast CSV (src/live_forecast.py): region, target_month, model, run, quantiles, p_drought
- data/processed/psa_region_rainfed_share.csv (src/build_psa_regions.py): rainfed share of palay production,
  mean of the full years 2021-2025; and psa_region_quarterly.csv for mean annual rainfed volume.

Rule (fixed before the live forecast is frozen; do not change after outcomes are known)
- Headline probability  P = equal-weight mean of p_drought over the three learned models in their
  UNIVARIATE runs (LightGBM, Chronos-2, TimesFM), averaged over the three target months.
  Why: in the E2015 backtest the +ONI runs of the ML models were clearly worse than climatology at 2-3 months;
  univariate runs were the safest. This choice is documented, not tuned on live outcomes.
- Exposure index = P x rainfed share (primary, as in CLAUDE.md section 9). Rank 1 = highest.
- Secondary: P x mean annual rainfed volume (tonnes), because a high share of a small production base
  affects fewer farmers than a lower share of a large one.
- Spread: min and max of P over ALL model/run combinations, and the climatology P, are shown so the
  uncertainty is visible. Where P is not above climatology the forecast adds nothing to a climate-only prior.

Caveats printed in the output: not an official warning (PAGASA is the authority); association with water source
only, not causation; at 3 months no model beat climatology in the backtests; P is coarse (9 quantiles, clipped to
[0.05, 0.95]); NCR has no PSA palay data and is not ranked.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import LIVE_THROUGH, ROOT  # noqa: E402

PROC = ROOT / "data" / "processed"
HEADLINE = [("lightgbm", "none"), ("chronos2", "none"), ("timesfm", "none")]


def build(fc: pd.DataFrame) -> pd.DataFrame:
    fc = fc.copy()
    fc["mr"] = list(zip(fc["model"], fc["run"]))
    head = fc[fc["mr"].isin(HEADLINE)]
    assert head["mr"].nunique() == len(HEADLINE), "headline models missing from the forecast file"
    out = head.groupby("region")["p_drought"].mean().rename("p_drought").to_frame()
    allp = fc[fc["model"] != "climatology"].groupby(["region", "model", "run"])["p_drought"].mean().reset_index()
    out["p_min_all_models"] = allp.groupby("region")["p_drought"].min()
    out["p_max_all_models"] = allp.groupby("region")["p_drought"].max()
    out["p_climatology"] = fc[fc["model"] == "climatology"].groupby("region")["p_drought"].mean()
    out["p_above_climatology"] = out["p_drought"] - out["p_climatology"]

    share = pd.read_csv(PROC / "psa_region_rainfed_share.csv").set_index("region")["rainfed_share"]
    q = pd.read_csv(PROC / "psa_region_quarterly.csv")
    vol = (q[q.year.between(2021, 2025)].groupby(["region", "year"])["rainfed_mt"].sum()
           .groupby("region").mean().rename("rainfed_mt_per_year"))
    out = out.join(share).join(vol)
    out["exposure_index"] = out["p_drought"] * out["rainfed_share"]
    out["exposure_volume_mt"] = out["p_drought"] * out["rainfed_mt_per_year"]
    out["rank_index"] = out["exposure_index"].rank(ascending=False, method="min")
    out["rank_volume"] = out["exposure_volume_mt"].rank(ascending=False, method="min")
    return out.sort_values("exposure_index", ascending=False)


def to_markdown(t: pd.DataFrame, source: str, preliminary: bool) -> str:
    L = ["# Drought exposure of rainfed palay, Nov 2026 - Jan 2027", ""]
    if preliminary:
        L += ["> **PRELIMINARY: built from a dry-run forecast, not the frozen live forecast.**", ""]
    L += [f"Source forecast: `{source}` (data through {LIVE_THROUGH}). Not an official warning; PAGASA is the authority.", "",
          "P = mean P(SPI-3 <= -1) over Nov-Jan, averaged over LightGBM, Chronos-2 and TimesFM (univariate runs). "
          "Exposure index = P x rainfed share of palay production (mean 2021-2025). "
          "Range = lowest to highest P across all model/run combinations; clim. = climatology P.", "",
          "| Rank | Region | P(drought) | Range (all models) | Clim. P | Rainfed share | Exposure index | Rainfed kt/yr | Rank by volume |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r, x in t.iterrows():
        if pd.isna(x.exposure_index):
            L.append(f"| n/a | {r} | {x.p_drought:.2f} | {x.p_min_all_models:.2f}-{x.p_max_all_models:.2f} | {x.p_climatology:.2f} | no PSA palay data | n/a | n/a | n/a |")
            continue
        L.append(f"| {int(x.rank_index)} | {r} | {x.p_drought:.2f} | {x.p_min_all_models:.2f}-{x.p_max_all_models:.2f} | "
                 f"{x.p_climatology:.2f} | {x.rainfed_share:.0%} | {x.exposure_index:.3f} | {x.rainfed_mt_per_year / 1000:,.0f} | {int(x.rank_volume)} |")
    L += ["", "## Caveats", "",
          "- Association with water source only, not causation; palay production is not yield, and rainfed share is a share of production, not of farmers.",
          "- At 3 months no model beat climatology in the E2015 or NEUTRAL backtests, so the later months of this forecast carry little skill beyond climatology; compare P with the climatology column.",
          "- P is coarse: interpolated from 9 quantiles and clipped to [0.05, 0.95]. Differences of a few hundredths are noise.",
          "- Weather is ERA5 at 1-3 city-based points per region (tropical rainfall is less reliable); BARMM point 1 was supplied manually.",
          "- NCR has no PSA palay data and is not ranked. Sulu and the Cotabato/Maguindanao boundary changes are not yet harmonised in the PSA aggregation (affects R09, R12, BARMM shares; verify)."]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    a = ap.parse_args()
    frozen = ROOT / "results" / f"live_forecast_{LIVE_THROUGH}.csv"
    dry = ROOT / "results" / f"live_forecast_{LIVE_THROUGH}.DRYRUN.csv"
    src = Path(a.input) if a.input else (frozen if frozen.exists() else dry)
    preliminary = "DRYRUN" in src.name
    fc = pd.read_csv(src)
    t = build(fc)
    tag = f"{LIVE_THROUGH}.DRYRUN" if preliminary else LIVE_THROUGH
    t.round(4).to_csv(ROOT / "results" / f"exposure_{tag}.csv")
    md = to_markdown(t, str(src.relative_to(ROOT)), preliminary)
    (ROOT / "results" / f"exposure_{tag}.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
