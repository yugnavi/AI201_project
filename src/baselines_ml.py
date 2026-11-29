"""Baselines (climatology, persistence), LightGBM quantile models and random forest.

Leakage handling (CLAUDE.md rules 1-4):
- SPI uses the event-specific 30-year reference (folds.event_spi).
- Features at origin t use SPI <= t and ONI <= t-1 (ONI lagged 1..3 months).
- Models are fitted ONCE per event on rows whose TARGET month <= fold.train_end (= window start - 1).
- LightGBM hyperparameters are fixed below; there is no tuning on test windows.

Usage:
    python src/baselines_ml.py --event E2015
    python src/baselines_ml.py --selftest
Output: results/forecasts/baselines_ml_<event>.parquet (schema in folds.py)
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import (CFG, HORIZONS, QUANTILES, ROOT, Fold, _synthetic_monthly, event_spi,  # noqa: E402
                   forecast_rows, load_monthly, make_folds, save_forecasts)

SPI_LAGS = [0, 1, 2, 3, 5, 8, 11]
ONI_LAGS = [1, 2, 3]          # ONI at t-1, t-2, t-3  (rule 3: never t)
RF_PARAMS = dict(n_estimators=300, min_samples_leaf=20, max_features=0.5, oob_score=True,
                 n_jobs=-1, random_state=CFG["seed"])     # fixed; no tuning on test windows
LGB_PARAMS = dict(n_estimators=150, learning_rate=0.05, num_leaves=15, min_child_samples=30,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1,
                  random_state=CFG["seed"])


def feature_frame(spi: pd.Series, oni: pd.Series | None, use_oni: bool) -> pd.DataFrame:
    """Features indexed by origin month t. Row t uses only SPI<=t and ONI<=t-1 by construction."""
    X = pd.DataFrame(index=spi.index)
    for l in SPI_LAGS:
        X[f"spi_l{l}"] = spi.shift(l)
    m = spi.index.month.values
    X["m_sin"], X["m_cos"] = np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)
    if use_oni:
        o = oni.reindex(spi.index) if oni is not None else pd.Series(np.nan, index=spi.index)
        for l in ONI_LAGS:
            X[f"oni_l{l}"] = o.shift(l)
    return X


def _oni_series(monthly: pd.DataFrame, region: str) -> pd.Series:
    g = monthly[monthly["region"] == region].set_index("month")["oni"].sort_index()
    return g.reindex(pd.period_range(g.index.min(), g.index.max(), freq="M"))


def fit_event(monthly: pd.DataFrame, event: str, folds: list[Fold]) -> dict:
    """Fit everything that needs training for one event. Returns a dict of fitted objects."""
    import lightgbm as lgb
    from sklearn.ensemble import RandomForestRegressor

    train_end = folds[0].train_end
    spis = event_spi(monthly, event)
    ref_s, ref_e = pd.Period(folds[0].spi_ref[0], "M"), pd.Period(folds[0].spi_ref[1], "M")
    out: dict = {"clim": {}, "pers_err": {}, "lgb": {}, "rf": {}}

    # climatology: SPI values in the reference period, per region x calendar month
    for r, s in spis.items():
        ref = s[(s.index >= ref_s) & (s.index <= ref_e)].dropna()
        out["clim"][r] = {m: np.quantile(ref[ref.index.month == m], QUANTILES) for m in range(1, 13)}

    # persistence spread: empirical error quantiles per horizon, pooled over regions, training period only
    for h in HORIZONS:
        err = []
        for s in spis.values():
            s2 = s[s.index <= train_end]
            err.append((s2.shift(-h) - s2).dropna().values)       # target month t+h <= train_end
        out["pers_err"][h] = np.quantile(np.concatenate(err), QUANTILES)

    # LightGBM: pooled over regions, one model per (run, horizon, quantile)
    for use_oni in (False, True):
        run = "oni" if use_oni else "none"
        frames = {h: [] for h in HORIZONS}
        for r, s in spis.items():
            X = feature_frame(s, _oni_series(monthly, r), use_oni)
            for h in HORIZONS:
                y = s.shift(-h)
                ok = (X.index + h <= train_end) & y.notna().values
                d = X[ok].copy()
                d["y"] = y[ok]
                frames[h].append(d.dropna())
        for h in HORIZONS:
            D = pd.concat(frames[h])
            if len(D) < 200:
                warnings.warn(f"{event} {run} h={h}: only {len(D)} training rows")
            feats = [c for c in D.columns if c != "y"]
            # random forest: point = mean of trees; quantiles = point + quantiles of OUT-OF-BAG residuals
            # (training data only), so the spread is not understated by in-sample fit.
            rf = RandomForestRegressor(**RF_PARAMS).fit(D[feats], D["y"])
            out["rf"][(run, h)] = (rf, feats, np.quantile(D["y"].values - rf.oob_prediction_, QUANTILES))
            for q in QUANTILES:
                mdl = lgb.LGBMRegressor(objective="quantile", alpha=q, **LGB_PARAMS)
                mdl.fit(D[feats], D["y"])
                out["lgb"][(run, h, q)] = (mdl, feats)
    return out


def predict_fold(fold: Fold, monthly_oni: pd.Series, fitted: dict) -> list[dict]:
    rows: list[dict] = []
    last = float(fold.spi_hist.iloc[-1])
    # climatology
    rows += forecast_rows(fold, "climatology", "none", {
        h: fitted["clim"][fold.region][(fold.origin + h).month] for h in HORIZONS})
    # persistence
    if np.isfinite(last):
        rows += forecast_rows(fold, "persistence", "none", {h: last + fitted["pers_err"][h] for h in HORIZONS})
    # LightGBM (features computed from the fold's own truncated histories -> same leakage guarantees)
    for use_oni in (False, True):
        run = "oni" if use_oni else "none"
        X = feature_frame(fold.spi_hist, fold.oni_hist, use_oni).iloc[[-1]]
        if X.isna().any(axis=1).iloc[0] and not use_oni:
            continue
        qh = {}
        for h in HORIZONS:
            qh[h] = np.array([fitted["lgb"][(run, h, q)][0].predict(X[fitted["lgb"][(run, h, q)][1]])[0]
                              for q in QUANTILES])
        rows += forecast_rows(fold, "lightgbm", run, qh)
        qr = {}
        for h in HORIZONS:
            rf, feats, resid_q = fitted["rf"][(run, h)]
            qr[h] = rf.predict(X[feats])[0] + resid_q
        rows += forecast_rows(fold, "random_forest", run, qr)
    return rows


def run_event(monthly: pd.DataFrame, event: str, regions: list[str] | None = None) -> list[dict]:
    folds = make_folds(monthly, event, regions)
    fitted = fit_event(monthly, event, folds)
    rows: list[dict] = []
    for f in folds:
        rows += predict_fold(f, None, fitted)
    return rows


def _self_test() -> None:
    m = _synthetic_monthly()
    rows = run_event(m, "E2015")
    df = pd.DataFrame(rows)
    assert {"climatology", "persistence", "lightgbm", "random_forest"} <= set(df["model"]), set(df["model"])
    assert set(df.loc[df["model"] == "lightgbm", "run"]) == {"none", "oni"}
    assert (df["q0.1"] <= df["q0.9"]).all()
    assert df["horizon"].isin(HORIZONS).all()
    # leakage check: changing precipitation AFTER the window start must not change any forecast
    m2 = m.copy()
    m2.loc[m2["month"] >= pd.Period("2015-08", "M"), "precip_mm"] *= 0.2
    m2.loc[m2["month"] >= pd.Period("2015-07", "M"), "oni"] += 5
    df2 = pd.DataFrame(run_event(m2, "E2015"))
    first = df[df["origin"] == "2015-07"].reset_index(drop=True)
    first2 = df2[df2["origin"] == "2015-07"].reset_index(drop=True)
    qc = [c for c in df.columns if c.startswith("q0")]
    # origin 2015-07: ONI at t is 2015-07 (altered) but only t-1 is allowed -> forecasts must be identical
    assert np.allclose(first[qc].values, first2[qc].values, equal_nan=True), "forecast depends on post-origin data"
    print("baselines_ml self-test OK;", len(df), "forecast rows")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", default="E2015")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        _self_test()
    else:
        rows = run_event(load_monthly(event=a.event), a.event)
        out = ROOT / "results" / "forecasts" / f"baselines_ml_{a.event}.parquet"
        save_forecasts(rows, out)
        print(f"wrote {out} ({len(rows)} rows)")
