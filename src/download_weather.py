"""Download daily ERA5 precipitation and mean temperature for every region point (Open-Meteo).

Usage:
    python src/download_weather.py            # all points, skips finished ones
    python src/download_weather.py --test     # one point, one month (quick connectivity check)

Output:
    data/raw/weather/<REGION>_p<k>.csv  columns: date, precipitation_sum, temperature_2m_mean
    data/raw/weather/MANIFEST.json      source URL pattern, model, dates, row counts, SHA-256

Notes:
* Open-Meteo Historical Weather API, no key for non-commercial use.
  Credit: "Generated using Copernicus Climate Change Service information".
* The whole series uses ONE model (ERA5) so 1940 and 2026 are comparable.
* Requests are split into chunks (config: chunk_years) with a pause, to respect rate limits.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "weather"
API = "https://archive-api.open-meteo.com/v1/archive"
VARS = "precipitation_sum,temperature_2m_mean"


def load_cfg():
    exp = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
    reg = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())["regions"]
    return exp, reg


def fetch(lat: float, lon: float, start: str, end: str, model: str, tz: str, retries: int = 8) -> pd.DataFrame:
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
        "daily": VARS, "models": model, "timezone": tz, "format": "csv",
    })
    url = f"{API}?{q}"
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                text = r.read().decode("utf-8")
            # Open-Meteo CSV: a location header block, a blank line, then the daily table.
            table = text.split("\n\n")[-1]
            df = pd.read_csv(io.StringIO(table))
            df.columns = [c.split(" (")[0] for c in df.columns]  # drop unit suffixes
            return df.rename(columns={"time": "date"})
        except Exception as e:
            # back off longer on rate limiting (HTTP 429) so we stay within Open-Meteo's published limits
            wait = (60 if "429" in str(e) else 10) * (attempt + 1)
            print(f"    retry {attempt + 1}/{retries} after error: {e} (waiting {wait}s)")
            time.sleep(wait)
    raise RuntimeError(f"failed: {url}")


def chunks(start: str, end: str, years: int):
    s = dt.date.fromisoformat(start)
    e = dt.date.fromisoformat(end)
    while s <= e:
        stop = min(dt.date(s.year + years, 1, 1) - dt.timedelta(days=1), e)
        yield s.isoformat(), stop.isoformat()
        s = stop + dt.timedelta(days=1)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    exp, regions = load_cfg()
    d = exp["data"]
    end = d["weather_end"] or (dt.date.today() - dt.timedelta(days=7)).isoformat()
    OUT.mkdir(parents=True, exist_ok=True)

    if args.test:
        df = fetch(15.49, 120.97, "2015-01-01", "2015-01-31", d["weather_model"], d["timezone"])
        print(df.head(), f"\n{len(df)} rows - connectivity OK")
        return 0

    manifest = []
    for code, info in regions.items():
        for k, (lat, lon) in enumerate(info["points"]):
            path = OUT / f"{code}_p{k}.csv"
            if path.exists():
                print(f"[{code} p{k}] exists, skipping")
            else:
                print(f"[{code} p{k}] {lat},{lon}")
                parts = []
                for s, e in chunks(d["weather_start"], end, d["chunk_years"]):
                    print(f"    {s} -> {e}")
                    parts.append(fetch(lat, lon, s, e, d["weather_model"], d["timezone"]))
                    time.sleep(8)
                pd.concat(parts).drop_duplicates("date").to_csv(path, index=False)
            n = sum(1 for _ in path.open()) - 1
            manifest.append({"region": code, "point": k, "lat": lat, "lon": lon, "file": path.name,
                             "rows": n, "sha256": sha256(path), "model": d["weather_model"],
                             "source": API, "variables": VARS, "end": end,
                             "recorded": dt.date.today().isoformat()})
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(f"done: {len(manifest)} point files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
