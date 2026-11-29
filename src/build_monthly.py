"""Daily point weather -> monthly regional series.

Usage:
    python src/build_monthly.py             # needs every point file
    python src/build_monthly.py --partial   # preliminary: skip regions with missing point files
                                            # (writes data/processed/PARTIAL.txt; check_data.py warns)

Steps:
1. For each point file: sum daily precipitation per month; mean daily temperature per month.
   A month counts only if at least 90% of its days have precipitation values.
2. Region value = mean across its points (only months where every point is complete).
3. Join ONI (if downloaded).

Output: data/processed/region_monthly.csv
        columns: region, month (YYYY-MM), precip_mm, tmean_c, n_points, oni
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "region_monthly.csv"
MIN_COVERAGE = 0.9


def monthly_point(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    df["month"] = df["date"].dt.to_period("M")
    g = df.groupby("month")
    out = pd.DataFrame({
        "precip_mm": g["precipitation_sum"].sum(min_count=1),
        "tmean_c": g["temperature_2m_mean"].mean(),
        "days_ok": g["precipitation_sum"].count(),
        "days": g.size(),
    })
    out.loc[out["days_ok"] < MIN_COVERAGE * out.index.days_in_month, "precip_mm"] = float("nan")
    return out[["precip_mm", "tmean_c"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true")
    args = ap.parse_args()
    regions = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())["regions"]
    marker = OUT.parent / "PARTIAL.txt"
    skipped = []
    rows = []
    for code, info in regions.items():
        if args.partial and not all((RAW / "weather" / f"{code}_p{k}.csv").exists() for k in range(len(info["points"]))):
            skipped.append(code)
            continue
        pts = [monthly_point(RAW / "weather" / f"{code}_p{k}.csv") for k in range(len(info["points"]))]
        precip = pd.concat([p["precip_mm"] for p in pts], axis=1)
        temp = pd.concat([p["tmean_c"] for p in pts], axis=1)
        reg = pd.DataFrame({
            "precip_mm": precip.mean(axis=1, skipna=False),   # NaN if any point incomplete
            "tmean_c": temp.mean(axis=1),
            "n_points": precip.notna().sum(axis=1),
        })
        reg["region"] = code
        rows.append(reg)
    df = pd.concat(rows).reset_index(names="month")
    df["month"] = df["month"].astype(str)

    oni_path = RAW / "oni" / "oni_monthly.csv"
    if oni_path.exists():
        df = df.merge(pd.read_csv(oni_path), on="month", how="left")
    else:
        df["oni"] = float("nan")
        print("ONI not found; run src/download_oni.py")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df[["region", "month", "precip_mm", "tmean_c", "n_points", "oni"]].sort_values(
        ["region", "month"]).to_csv(OUT, index=False)
    if skipped:
        marker.write_text("PARTIAL build: regions skipped (weather download incomplete): " + ", ".join(skipped) + "\n")
        print(f"PARTIAL: skipped {len(skipped)} regions with missing point files: {', '.join(skipped)}")
    elif marker.exists():
        marker.unlink()
    print(f"wrote {OUT} ({len(df)} rows, {df['region'].nunique()} regions)")


if __name__ == "__main__":
    main()
