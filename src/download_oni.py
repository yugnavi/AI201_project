"""Download NOAA CPC Oceanic Nino Index (ONI) and convert to a monthly table.

Usage:
    python src/download_oni.py
    python src/download_oni.py --file path/to/oni.ascii.txt   # if you downloaded it by hand

Source: https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt
Format: SEAS YR TOTAL ANOM (3-month running season, e.g. DJF 1950).
Each season is assigned to its CENTRE month (DJF -> Jan, ..., NDJ -> Dec).

Leakage note: the ONI for month m uses SST from m+1, so it is only known about one month
later. When used as a covariate, a forecast made at origin t may use ONI up to t-1 only.

Output: data/raw/oni/oni_monthly.csv  columns: month (YYYY-MM), oni
"""
from __future__ import annotations

import argparse
import io
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "oni"
URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
CENTRE = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
          "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


def parse(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text), sep=r"\s+")
    df = df[df["SEAS"].isin(CENTRE)]
    df["month"] = [f"{int(y):04d}-{CENTRE[s]:02d}" for s, y in zip(df["SEAS"], df["YR"])]
    return df[["month", "ANOM"]].rename(columns={"ANOM": "oni"}).reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.file:
        text = Path(args.file).read_text()
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            text = r.read().decode("utf-8")
        (OUT / "oni.ascii.txt").write_text(text)
    df = parse(text)
    df.to_csv(OUT / "oni_monthly.csv", index=False)
    print(df.tail(6).to_string(index=False))
    print(f"{len(df)} months, {df['month'].iloc[0]} to {df['month'].iloc[-1]}")


if __name__ == "__main__":
    main()
