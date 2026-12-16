"""Two ENSO-aware baselines in the same forecast schema as the frozen models.

    .venv/bin/python extra/oni_baselines.py --event E2015

oni_phase: quantiles of SPI(t+h) from training rows in the same ENSO phase (ONI(t-1) warm, cold or neutral).
oni_reg:   pooled linear regression on SPI(t), ONI(t-1) and seasonal terms, with residual quantiles.
Same leakage rules as the frozen models. Output: results/forecasts/oni_baselines_<event>.parquet.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extra"))
import run_extra  # noqa: F401,E402  (injects the extra event windows into folds.CFG)
import folds  # noqa: E402
from folds import HORIZONS, QUANTILES, event_spi, forecast_rows, load_monthly, make_folds, save_forecasts  # noqa: E402


def phase(o):
    return np.where(o >= 0.5, 1, np.where(o <= -0.5, -1, 0))


def design(s_t, o_prev, month_t):
    ang = 2 * np.pi * month_t / 12
    sn, cs = np.sin(ang), np.cos(ang)
    return np.column_stack([np.ones(len(s_t)), s_t, o_prev, o_prev * sn, o_prev * cs, sn, cs])


def training_rows(monthly, event, train_end):
    spis = event_spi(monthly, event)
    rows = {h: [] for h in HORIZONS}
    for r, s in spis.items():
        o = monthly[monthly["region"] == r].set_index("month")["oni"].sort_index()
        o = o.reindex(pd.period_range(o.index.min(), o.index.max(), freq="M"))
        for h in HORIZONS:
            idx = s.index[(s.index + h <= train_end)]
            d = pd.DataFrame({"s_t": s.reindex(idx).values, "o_prev": o.reindex(idx - 1).values,
                              "y": s.reindex(idx + h).values, "m_t": idx.month, "m_tgt": (idx + h).month}, index=idx)
            rows[h].append(d.dropna())
    return {h: pd.concat(v) for h, v in rows.items()}


def run_event(monthly, event):
    folds_ = make_folds(monthly, event)
    train_end = folds_[0].train_end
    D = training_rows(monthly, event, train_end)
    coef, resq = {}, {}
    for h in HORIZONS:
        d = D[h]
        X = design(d.s_t.values, d.o_prev.values, d.m_t.values)
        b, *_ = np.linalg.lstsq(X, d.y.values, rcond=None)
        coef[h] = b
        resq[h] = np.quantile(d.y.values - X @ b, QUANTILES)
    rows = []
    for f in folds_:
        o_last = float(f.oni_hist.iloc[-1]) if len(f.oni_hist.dropna()) else np.nan
        s_t = float(f.spi_hist.iloc[-1])
        if not np.isfinite(o_last) or not np.isfinite(s_t):
            continue
        qa, qb = {}, {}
        for h in HORIZONS:
            x = design(np.array([s_t]), np.array([o_last]), np.array([f.origin.month]))
            qb[h] = float((x @ coef[h])[0]) + resq[h]
            d = D[h]
            dm = (d.m_tgt - (f.origin + h).month).abs()
            dm = np.minimum(dm, 12 - dm)
            sel = (dm <= 1) & (phase(d.o_prev.values) == phase(np.array([o_last]))[0])
            qa[h] = np.quantile(d.y.values[sel.values], QUANTILES) if sel.sum() >= 30 else np.full(len(QUANTILES), np.nan)
        if all(np.isfinite(v).all() for v in qa.values()):
            rows += forecast_rows(f, "oni_phase", "oni", qa)
        rows += forecast_rows(f, "oni_reg", "oni", qb)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", required=True)
    a = ap.parse_args()
    rows = run_event(load_monthly(event=a.event), a.event)
    out = ROOT / "results" / "forecasts" / f"oni_baselines_{a.event}.parquet"
    save_forecasts(rows, out)
    df = pd.DataFrame(rows)
    print(f"wrote {out} ({len(rows)} rows); models: {df.groupby('model').size().to_dict()}")
