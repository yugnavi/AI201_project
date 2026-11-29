"""Go/no-go data check for the drought study.

Usage:
    python src/check_data.py

Reports (also saved to results/data_check.txt):
1. Per region: first/last month, missing months.
2. ONI coverage and the latest ONI month (needed for the live forecast).
3. Sanity check of the science: SPI-3 during each Super El Nino window, using a
   reference period that ends before the window. Most regions should show drought
   (SPI <= -1) in 1997-98 and 2015-16. If almost none do, something is wrong
   (units, aggregation, or the reanalysis) -> stop and investigate.
4. Live readiness: is data available through config live.data_through?
"""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd
import yaml

from spi import reference_for, spi

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    exp = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
    df = pd.read_csv(ROOT / "data" / "processed" / "region_monthly.csv")
    thr = exp["target"]["drought_threshold"]
    k = exp["target"]["scale_months"]
    buf = io.StringIO()
    marker = ROOT / "data" / "processed" / "PARTIAL.txt"
    with redirect_stdout(buf):
        if marker.exists():
            print("!! PARTIAL DATA - PRELIMINARY ONLY, NOT A GO/NO-GO !!")
            print("!! " + marker.read_text().strip())
            print()
        print("== 1. Coverage per region")
        for reg, g in df.groupby("region"):
            g = g.dropna(subset=["precip_mm"])
            full = pd.period_range(g["month"].min(), g["month"].max(), freq="M")
            print(f"  {reg:9s} {g['month'].min()} to {g['month'].max()}  missing months: {len(full) - len(g)}")

        print("\n== 2. ONI")
        oni = df.dropna(subset=["oni"]).drop_duplicates("month")
        if len(oni):
            print(f"  {oni['month'].min()} to {oni['month'].max()}; latest value {oni['oni'].iloc[-1]:+.2f}")
        else:
            print("  missing - run src/download_oni.py")

        print(f"\n== 3. SPI-{k} during event windows (share of regions with any month <= {thr})")
        for key, ev in exp["events"].items():
            ref = reference_for(ev["origin_start"], exp["target"]["reference_years"])
            hits, mins = 0, []
            for reg, g in df.groupby("region"):
                s = spi(g.set_index("month")["precip_mm"], k, *ref)
                w = s[ev["origin_start"]:ev["origin_end"]]
                mins.append(w.min())
                hits += int((w <= thr).any())
            n = df["region"].nunique()
            print(f"  {ev['label']:24s} ref {ref[0]}..{ref[1]}  regions in drought: {hits}/{n}  "
                  f"median min SPI: {pd.Series(mins).median():+.2f}")

        print("\n== 4. Live readiness")
        last = df.dropna(subset=["precip_mm"])["month"].max()
        need = exp["live"]["data_through"]
        print(f"  latest complete month: {last}; needed: {need} -> {'READY' if last >= need else 'NOT YET'}")
    text = buf.getvalue()
    print(text)
    out = ROOT / "results" / "data_check.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)


if __name__ == "__main__":
    main()
