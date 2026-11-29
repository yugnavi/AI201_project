"""Spot-check data/raw/weather/BARMM_p1.csv (supplied manually) against the Open-Meteo API.

Uses the SAME request parameters as src/download_weather.py (ERA5, Asia/Manila, same daily variables).
Only the public coordinates and dates are sent. Read-only on data/raw; writes results/barmm_spotcheck.csv.
Usage: .venv/bin/python tools/spotcheck_barmm.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import download_weather as dw  # noqa: E402

exp, reg = dw.load_cfg()
lat, lon = reg["BARMM"]["points"][1]
local = pd.read_csv(ROOT / "data/raw/weather/BARMM_p1.csv", parse_dates=["date"]).set_index("date")
rows = []
for a, b in [("1983-01-01", "1983-12-31"), ("1998-01-01", "1998-12-31"), ("2015-07-01", "2016-06-30"), ("2026-01-01", "2026-10-31")]:
    try:
        api = dw.fetch(lat, lon, a, b, exp["data"]["weather_model"], exp["data"]["timezone"], retries=1)
    except Exception as e:
        print("API unavailable for", a, b, "->", str(e)[:120]); continue
    api["date"] = pd.to_datetime(api["date"]); api = api.set_index("date")
    j = api.join(local, rsuffix="_local", how="inner")
    for v in ("precipitation_sum", "temperature_2m_mean"):
        d = (j[v] - j[v + "_local"]).abs()
        rows.append(dict(window=f"{a}..{b}", var=v, n=len(j), n_nan_api=int(j[v].isna().sum()), n_nan_local=int(j[v + "_local"].isna().sum()),
                         max_abs_diff=float(d.max()), n_diff_gt_0p05=int((d > 0.05).sum())))
    import time; time.sleep(5)
out = pd.DataFrame(rows); print(out.to_string(index=False))
if len(out): out.to_csv(ROOT / "results/barmm_spotcheck.csv", index=False)
