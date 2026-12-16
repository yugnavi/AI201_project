"""Interim score of the frozen live forecast for its first target month (2026-11, horizon 1).

    .venv/bin/python extra/score_live_nov.py

Checks the SHA-256 hashes in results/LIVE_MANIFEST.json, downloads Oct-Nov 2026 ERA5 rain into
data/raw/weather_live_addendum/ (frozen data are not touched), and writes results/live_score_2026-11.csv.
The frozen forecast file is only read.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import download_weather as dw  # noqa: E402
from spi import spi  # noqa: E402
import score as sc  # noqa: E402

man = json.loads((ROOT / "results/LIVE_MANIFEST.json").read_text())
bad = []
n_chk = 0
for key in ["forecast_file", "model_parquets", "data_files", "code_files", "config_files"]:
    for f, h in man[key].items():
        n_chk += 1
        if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
            bad.append(f)
print(f"manifest hashes checked: {n_chk}; mismatches: {bad}")

reg = yaml.safe_load((ROOT / "config/regions.yaml").read_text())["regions"]
outdir = ROOT / "data/raw/weather_live_addendum"
outdir.mkdir(exist_ok=True)
rows = []
for r, v in reg.items():
    for k, (lat, lon) in enumerate(v["points"]):
        f = outdir / f"{r}_p{k}.csv"
        if not f.exists():
            df = dw.fetch(lat, lon, "2026-10-01", "2026-11-30", "era5", "Asia/Manila")
            df.to_csv(f, index=False)
            time.sleep(1.5)
        d = pd.read_csv(f)
        d["month"] = pd.PeriodIndex(pd.to_datetime(d["date"]), freq="M")
        g = d.groupby("month")["precipitation_sum"].agg(["sum", "count"]).reset_index()
        g["region"], g["pt"] = r, k
        rows.append(g)
pts = pd.concat(rows)
pts = pts[pts["count"] >= np.where(pts["month"].astype(str) == "2026-11", 27, 28)]       # >= 90% of days
reg_m = pts.groupby(["region", "month"])["sum"].mean().reset_index()
frozen = pd.read_csv(ROOT / "data/processed/region_monthly.csv")
frozen["month"] = pd.PeriodIndex(frozen["month"], freq="M")
chk = frozen[frozen.month == "2026-10"].set_index("region")["precip_mm"]
new_oct = reg_m[reg_m.month == "2026-10"].set_index("region")["sum"]
print("Oct 2026 regional rain, re-downloaded vs frozen: max abs diff mm =", float((new_oct - chk).abs().max()))
nov = reg_m[reg_m.month == "2026-11"].set_index("region")["sum"]
obs = {}
for r, g in frozen.groupby("region"):
    p = g.set_index("month")["precip_mm"].sort_index()
    p.loc[pd.Period("2026-11", "M")] = nov[r]                     # November from the addendum download
    s = spi(p, 3, "1996-01", "2025-12")
    obs[r] = float(s[pd.Period("2026-11", "M")])
obs = pd.Series(obs, name="obs")
print("Observed SPI-3 Nov 2026: regions with SPI<=-1:", int((obs <= -1).sum()), "of", len(obs), "| mean", round(obs.mean(), 2))

fc = pd.read_csv(ROOT / "results/live_forecast_2026-10.csv")
fc = fc[fc["target_month"] == "2026-11"].copy()
fc["obs"] = fc["region"].map(obs)
qc = [c for c in fc.columns if c.startswith("q0.")]
fc["crps"] = sc.crps_from_quantiles(fc[qc].to_numpy(float), fc["obs"].to_numpy(float))
fc["abs_err"] = (fc["obs"] - fc["q0.5"]).abs()
fc["is_drought"] = fc["obs"] <= -1
fc["alarm"] = fc["p_drought"] >= 0.5
res = []
for (m, run), g in fc.groupby(["model", "run"]):
    res.append({"model": m, "run": run, "n": len(g), "mae": g.abs_err.mean(), "crps": g.crps.mean(),
                "hit": (g.alarm & g.is_drought).sum() / max(g.is_drought.sum(), 1),
                "fa": (g.alarm & ~g.is_drought).sum() / max((~g.is_drought).sum(), 1),
                "auc": sc.roc_auc(g.p_drought.values, g.is_drought.values),
                "brier": float(((g.p_drought - g.is_drought) ** 2).mean())})
res = pd.DataFrame(res)
c = res[res.model == "climatology"].iloc[0]
res["crps_skill"] = 1 - res.crps / c.crps
res["mae_skill"] = 1 - res.mae / c.mae
res["brier_skill"] = 1 - res.brier / c.brier
res["n_drought"] = int(fc.drop_duplicates("region").is_drought.sum())
res.to_csv(ROOT / "results/live_score_2026-11.csv", index=False)
print(res.round(3).to_string(index=False))
