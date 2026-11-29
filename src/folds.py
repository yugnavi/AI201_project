"""Forecast folds with leakage asserts (CLAUDE.md rules 1-4).

For one event window and one region this module yields, per forecast origin t:
  - spi history up to and including t        (rule 2)
  - ONI history up to t-1 only               (rule 3)
  - targets SPI(t+1..t+3)
  - the training cut-off for ML models: only target months strictly before the window start (rule 4)

SPI is fitted on the 30 years before the window (rule 1) via spi.reference_for.

Shared forecast schema (all models write this; scoring reads it):
  event, region, origin, target_month, horizon, model, run, q0.1 .. q0.9

Usage:
    python src/folds.py            # self-test on synthetic data (no real data needed)
    python src/folds.py E2015      # summary of real folds (needs data/processed/region_monthly.csv)
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spi import reference_for, spi  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
QUANTILES: list[float] = CFG["quantiles"]
HORIZONS: list[int] = CFG["horizons"]
SCALE: int = CFG["target"]["scale_months"]
REF_YEARS: int = CFG["target"]["reference_years"]
QCOLS = [f"q{q:g}" for q in QUANTILES]
SCHEMA_COLS = ["event", "region", "origin", "target_month", "horizon", "model", "run"] + QCOLS
MONTHLY_CSV = ROOT / "data" / "processed" / "region_monthly.csv"


@dataclass
class Fold:
    event: str
    region: str
    origin: pd.Period
    spi_hist: pd.Series      # index Period[M], ends exactly at origin
    oni_hist: pd.Series      # ends exactly at origin - 1 month (may be all NaN if no ONI)
    targets: dict            # horizon -> true SPI(t+h) (NaN if unobserved)
    train_end: pd.Period     # ML may only train on rows whose TARGET month < window start
    spi_ref: tuple[str, str]


# Live event: a single origin = live.data_through. Registered here (not in the yaml) so check_data.py
# and the backtest loops never treat it as a backtest window.
LIVE_THROUGH: str = CFG["live"]["data_through"]
CFG["events"]["LIVE"] = {"label": "Live forecast", "origin_start": LIVE_THROUGH,
                         "origin_end": LIVE_THROUGH, "essential": True}


def load_monthly(path: Path = MONTHLY_CSV, event: str | None = None) -> pd.DataFrame:
    """Load the regional monthly table. For event LIVE, drop every month after live.data_through
    (rule 5: the frozen forecast must not see anything newer, even if the CSV was refreshed)."""
    df = pd.read_csv(path)
    df["month"] = pd.PeriodIndex(df["month"], freq="M")
    if event == "LIVE":
        df = df[df["month"] <= pd.Period(LIVE_THROUGH, "M")].reset_index(drop=True)
    return df


def event_spi(monthly: pd.DataFrame, event: str, scale: int = SCALE) -> dict[str, pd.Series]:
    """SPI per region for one event; reference = 30 years before the window (rule 1)."""
    ev = CFG["events"][event]
    ref_s, ref_e = reference_for(ev["origin_start"], REF_YEARS)
    assert pd.Period(ref_e, "M") < pd.Period(ev["origin_start"], "M"), "reference leaks into window"
    out = {}
    for region, g in monthly.groupby("region"):
        p = g.set_index("month")["precip_mm"].sort_index()
        full = pd.period_range(p.index.min(), p.index.max(), freq="M")
        p = p.reindex(full)                       # explicit gaps -> NaN, no silent shifts
        out[region] = spi(p, scale, ref_s, ref_e)
    return out


def make_folds(monthly: pd.DataFrame, event: str, regions: list[str] | None = None,
               spi_by_region: dict[str, pd.Series] | None = None) -> list[Fold]:
    ev = CFG["events"][event]
    o0, o1 = pd.Period(ev["origin_start"], "M"), pd.Period(ev["origin_end"], "M")
    spis = spi_by_region or event_spi(monthly, event)
    ref = reference_for(ev["origin_start"], REF_YEARS)
    folds: list[Fold] = []
    for region, s in spis.items():
        if regions and region not in regions:
            continue
        g = monthly[monthly["region"] == region].set_index("month")["oni"].sort_index()
        oni = g.reindex(pd.period_range(g.index.min(), g.index.max(), freq="M"))
        for origin in pd.period_range(o0, o1, freq="M"):
            fold = Fold(
                event=event, region=region, origin=origin,
                spi_hist=s[s.index <= origin],
                oni_hist=oni[oni.index <= origin - 1],            # rule 3
                targets={h: float(s.get(origin + h, np.nan)) for h in HORIZONS},
                train_end=o0 - 1,                                 # rule 4: last usable target month
                spi_ref=ref,
            )
            check_fold(fold, ev["origin_start"])
            folds.append(fold)
    return folds


def check_fold(f: Fold, window_start: str) -> None:
    """Leakage asserts. Raise if any rule is violated."""
    assert f.spi_hist.index.max() == f.origin, f"{f.region} {f.origin}: SPI history must end at origin"
    if len(f.oni_hist):
        assert f.oni_hist.index.max() <= f.origin - 1, f"{f.region} {f.origin}: ONI must end at t-1"
    assert pd.Period(f.spi_ref[1], "M") < pd.Period(window_start, "M"), "SPI reference overlaps window"
    assert f.train_end < pd.Period(window_start, "M"), "ML training cut-off inside window"


def empty_forecasts() -> pd.DataFrame:
    return pd.DataFrame(columns=SCHEMA_COLS)


def forecast_rows(fold: Fold, model: str, run: str, quantiles_by_h: dict[int, np.ndarray]) -> list[dict]:
    """quantiles_by_h[h] = array of len(QUANTILES), will be sorted (monotone) before saving."""
    rows = []
    for h, q in quantiles_by_h.items():
        q = np.sort(np.asarray(q, dtype=float))
        row = {"event": fold.event, "region": fold.region, "origin": str(fold.origin),
               "target_month": str(fold.origin + h), "horizon": h, "model": model, "run": run}
        row.update(dict(zip(QCOLS, q)))
        rows.append(row)
    return rows


def save_forecasts(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=SCHEMA_COLS).to_parquet(path, index=False)


def _synthetic_monthly(seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    months = pd.period_range("1950-01", "2017-12", freq="M")
    rows = []
    for region in ["A", "B"]:
        seas = 200 + 150 * np.sin((months.month.values - 3) / 12 * 2 * np.pi)
        p = rng.gamma(4.0, np.maximum(seas, 20) / 4.0)
        rows.append(pd.DataFrame({"region": region, "month": months, "precip_mm": p,
                                  "oni": rng.normal(size=len(months))}))
    return pd.concat(rows, ignore_index=True)


def _self_test() -> None:
    m = _synthetic_monthly()
    folds = make_folds(m, "E2015")
    assert len(folds) == 2 * 11, len(folds)
    f = folds[0]
    assert f.origin == pd.Period("2015-07", "M")
    assert f.oni_hist.index.max() == pd.Period("2015-06", "M")
    assert f.train_end == pd.Period("2015-06", "M")
    # SPI of a pre-window month must not change when post-origin precipitation is altered (no leakage)
    m2 = m.copy()
    m2.loc[m2["month"] > pd.Period("2015-07", "M"), "precip_mm"] *= 0.1
    f2 = make_folds(m2, "E2015")[0]
    assert np.allclose(f.spi_hist.dropna().values, f2.spi_hist.dropna().values), "history changed with future data"
    # a violated fold must be caught
    bad = Fold(**{**f.__dict__, "spi_hist": f.spi_hist.iloc[:-1]})
    try:
        check_fold(bad, "2015-07")
    except AssertionError:
        pass
    else:
        raise SystemExit("leak check failed to trigger")
    rows = forecast_rows(f, "x", "none", {1: np.linspace(-1, 1, len(QUANTILES))[::-1]})
    assert rows[0]["q0.1"] < rows[0]["q0.9"]
    print("folds self-test OK")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        fs = make_folds(load_monthly(event=sys.argv[1]), sys.argv[1])  # LIVE gets truncated at data_through (rule 5)
        print(f"{len(fs)} folds, {len({f.region for f in fs})} regions; first={fs[0].origin} last={fs[-1].origin}")
    else:
        _self_test()
