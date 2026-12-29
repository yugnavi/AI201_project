"""Score the frozen live forecast for one target month (2026-11, 2026-12 or 2027-01).

    .venv/bin/python extra/score_live.py --month 2026-11 --check   # recompute and compare, writes no score file
    .venv/bin/python extra/score_live.py --month 2026-12           # writes results/live_score_2026-12.csv

Same method as extra/score_live_nov.py, for any target month. Differences: every day from 2026-10-01 to the
end of the scored month must be present at every region point, otherwise nothing is scored or cached; an
existing score file is not replaced without --overwrite. The frozen forecast and data are only read.
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import download_weather as dw  # noqa: E402
from spi import spi  # noqa: E402
import score as sc  # noqa: E402

START = "2026-10-01"          # last frozen month, re-downloaded to check consistency
ADDENDUM = ROOT / "data/raw/weather_live_addendum"


def check_manifest() -> None:
    man = json.loads((ROOT / "results/LIVE_MANIFEST.json").read_text())
    bad, n = [], 0
    for key in ["forecast_file", "model_parquets", "data_files", "code_files", "config_files"]:
        for f, h in man[key].items():
            n += 1
            if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
                bad.append(f)
    print(f"manifest hashes checked: {n}; mismatches: {bad}")
    # score.py gained ROC AUC after the freeze; anything else changing would invalidate the score
    unexpected = [f for f in bad if f != "src/score.py"]
    if unexpected:
        sys.exit(f"STOP: frozen files changed: {unexpected}")


def complete(d: pd.DataFrame, end: pd.Timestamp) -> bool:
    days = pd.date_range(START, end)
    rain = d.set_index(pd.to_datetime(d["date"]))["precipitation_sum"]
    return bool(rain.reindex(days).notna().all())


def load_rain(month: pd.Period, wdir: Path, offline: bool) -> pd.DataFrame:
    """Regional monthly rain (mean of points), Oct 2026 .. month."""
    end = month.end_time.normalize()
    reg = yaml.safe_load((ROOT / "config/regions.yaml").read_text())["regions"]
    rows = []
    for r, v in reg.items():
        for k, (lat, lon) in enumerate(v["points"]):
            f = wdir / f"{r}_p{k}.csv"
            if f.exists():
                d = pd.read_csv(f)
            elif offline:
                sys.exit(f"STOP: missing {f}")
            else:
                d = dw.fetch(lat, lon, START, str(end.date()), "era5", "Asia/Manila")
                time.sleep(1.5)
            if not complete(d, end):
                sys.exit(f"STOP: {r} point {k} does not have every day up to {end.date()}. "
                         "ERA5 is not ready yet (or a cached file is short); try again later.")
            if not f.exists():
                wdir.mkdir(parents=True, exist_ok=True)
                d.to_csv(f, index=False)
            d = d[pd.to_datetime(d["date"]) <= end]
            g = d.groupby(pd.PeriodIndex(pd.to_datetime(d["date"]), freq="M"))["precipitation_sum"].sum()
            rows.append(pd.DataFrame({"region": r, "pt": k, "month": g.index, "mm": g.values}))
    return pd.concat(rows).groupby(["region", "month"])["mm"].mean().reset_index()


def observed_spi(rain: pd.DataFrame, month: pd.Period) -> pd.Series:
    frozen = pd.read_csv(ROOT / "data/processed/region_monthly.csv")
    frozen["month"] = pd.PeriodIndex(frozen["month"], freq="M")
    last = pd.Period(START, "M")
    new_oct = rain[rain.month == last].set_index("region")["mm"]
    old_oct = frozen[frozen.month == last].set_index("region")["precip_mm"]
    print("Oct 2026 regional rain, re-downloaded vs frozen: max abs diff mm =", float((new_oct - old_oct).abs().max()))
    obs = {}
    for r, g in frozen.groupby("region"):
        p = g.set_index("month")["precip_mm"].sort_index()
        new = rain[(rain.region == r) & (rain.month > last)].set_index("month")["mm"]
        p = pd.concat([p[p.index <= last], new.sort_index()])
        obs[r] = float(spi(p, 3, "1996-01", "2025-12")[month])
    return pd.Series(obs, name="obs")


def score(obs: pd.Series, month: pd.Period) -> pd.DataFrame:
    fc = pd.read_csv(ROOT / "results/live_forecast_2026-10.csv")
    fc = fc[fc["target_month"] == str(month)].copy()
    fc["obs"] = fc["region"].map(obs)
    assert len(fc) and fc.obs.notna().all(), "forecast rows without an observation"
    qc = [c for c in fc.columns if c.startswith("q0.")]
    fc["crps"] = sc.crps_from_quantiles(fc[qc].to_numpy(float), fc["obs"].to_numpy(float))
    fc["abs_err"] = (fc["obs"] - fc["q0.5"]).abs()
    fc["is_drought"] = fc["obs"] <= -1
    fc["alarm"] = fc["p_drought"] >= 0.5
    res = []
    for (m, run), g in fc.groupby(["model", "run"]):
        ev, al = g.is_drought, g.alarm
        res.append({"model": m, "run": run, "n": len(g), "mae": g.abs_err.mean(), "crps": g.crps.mean(),
                    "hit": (al & ev).sum() / ev.sum() if ev.any() else float("nan"),
                    "fa": (al & ~ev).sum() / (~ev).sum() if (~ev).any() else float("nan"),
                    "auc": sc.roc_auc(g.p_drought.values, ev.values),
                    "brier": float(((g.p_drought - ev) ** 2).mean())})
    res = pd.DataFrame(res)
    c = res[res.model == "climatology"].iloc[0]
    for k in ["crps", "mae", "brier"]:
        res[f"{k}_skill"] = 1 - res[k] / c[k]
    res["n_drought"] = int(fc.drop_duplicates("region").is_drought.sum())
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", required=True, choices=["2026-11", "2026-12", "2027-01"])
    ap.add_argument("--check", action="store_true", help="compare with the existing score file, do not write it")
    ap.add_argument("--overwrite", action="store_true", help="replace an existing score file")
    ap.add_argument("--weather-dir", type=Path, help="testing: read rain files from here, no download")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results")
    a = ap.parse_args()
    month = pd.Period(a.month, "M")
    out = a.out_dir / f"live_score_{month}.csv"

    if a.check and not out.exists():
        sys.exit(f"STOP: nothing to check against ({out})")
    if not a.check and out.exists() and not a.overwrite:
        sys.exit(f"STOP: {out} exists; use --check to compare or --overwrite to replace it")
    if not a.weather_dir and dt.date.today() <= month.end_time.date():
        sys.exit(f"STOP: {month} has not ended yet")

    check_manifest()
    # November keeps the files score_live_nov.py downloaded; later months get their own folder
    wdir = a.weather_dir or (ADDENDUM if a.month == "2026-11" else ADDENDUM / a.month)
    rain = load_rain(month, wdir, offline=a.weather_dir is not None)
    if month > pd.Period("2026-11", "M") and not a.weather_dir and ADDENDUM.exists():
        nov = pd.Period("2026-11", "M")
        first = load_rain(nov, ADDENDUM, offline=True)
        diff = (rain[rain.month == nov].set_index("region")["mm"] - first[first.month == nov].set_index("region")["mm"])
        print("Nov 2026 regional rain, this download vs November scoring: max abs diff mm =", float(diff.abs().max()))
    obs = observed_spi(rain, month)
    print(f"Observed SPI-3 {month}: regions with SPI<=-1: {int((obs <= -1).sum())} of {len(obs)} | mean {obs.mean():.2f}")
    res = score(obs, month)
    print(res.round(3).to_string(index=False))

    if a.check:
        pd.testing.assert_frame_equal(res, pd.read_csv(out), check_dtype=False, rtol=1e-9, atol=1e-12)
        print(f"CHECK PASSED: matches {out.name}")
    else:
        a.out_dir.mkdir(parents=True, exist_ok=True)
        res.to_csv(out, index=False)
        obs.rename_axis("region").to_csv(a.out_dir / f"live_obs_{month}.csv")
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
