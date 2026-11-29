"""Zero-shot time-series foundation model forecasts of regional SPI-3.

Run each model in its own venv:
    .venv-chronos/bin/python src/run_tsfm.py --model chronos2 --event E2015 [--oni]
    .venv-timesfm/bin/python src/run_tsfm.py --model timesfm  --event E2015 [--oni]
    .venv-timestral/bin/python src/run_tsfm.py --model timestral --event E2015 [--oni]
    <venv>/bin/python src/run_tsfm.py --model chronos2 --smoke     # synthetic data, shape/leakage check only

Fixed settings (set BEFORE any test score; do not change after seeing results, rule 4):
- context = last CONTEXT months of SPI-3 up to and including the origin
- horizon = max(horizons); quantile levels from config (0.1..0.9)
- no fine-tuning, no tuning on test windows

ONI handling (rule 3: ONI up to t-1 only)
- chronos2: ONI is a PAST covariate padded to the target length (value at t is NaN); native support.
- timestral: ONI as a PAST covariate (native, like chronos2), padded so the value at t is NaN.
- timesfm : TimesFM 2.5's covariate path (forecast_with_covariates / XReg) needs covariate values over
            the forecast horizon, which are unknown at origin. We therefore carry the last known ONI (t-1) forward
            over the horizon ("ONI persistence"). This is a design choice, NOT a native past-covariate mode;
            state it in the methods. Verify that the XReg path behaves sensibly before relying on the result.
Output: results/forecasts/<model>_<event>_<run>.parquet (schema in folds.py)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import (CFG, HORIZONS, QUANTILES, ROOT, Fold, _synthetic_monthly, forecast_rows,  # noqa: E402
                   load_monthly, make_folds, save_forecasts)

CONTEXT = 240                 # months of history given to the model (fixed)
HMAX = max(HORIZONS)


def clean_context(s: pd.Series) -> np.ndarray:
    """Last CONTEXT values; drop leading NaN; linearly interpolate interior gaps. Same for all models."""
    x = s.iloc[-CONTEXT:]
    x = x[x.first_valid_index():] if x.notna().any() else x
    return x.interpolate(limit_direction="both").to_numpy(dtype=np.float32)


def oni_aligned(f: Fold, n: int) -> np.ndarray:
    """ONI aligned to the last n SPI months; value at the origin month is NaN (ONI known only to t-1)."""
    idx = pd.period_range(f.origin - (n - 1), f.origin, freq="M")
    return f.oni_hist.reindex(idx).to_numpy(dtype=np.float32)       # oni_hist ends at t-1 -> last entry NaN


def run_chronos2(folds: list[Fold], use_oni: bool) -> list[dict]:
    import torch
    from chronos import Chronos2Pipeline

    hf = CFG["models"]["tsfm"]["chronos2"]
    pipe = Chronos2Pipeline.from_pretrained(hf["hf_id"], revision=hf.get("revision"), device_map="cpu")
    inputs = []
    for f in folds:
        y = clean_context(f.spi_hist)
        d = {"target": y}
        if use_oni:
            o = oni_aligned(f, len(y))
            assert np.isnan(o[-1]), "ONI at origin must be unknown"
            d["past_covariates"] = {"oni": o}
        inputs.append(d)
    rows: list[dict] = []
    with torch.no_grad():
        for i in range(0, len(inputs), 64):
            q, _ = pipe.predict_quantiles(inputs[i:i + 64], prediction_length=HMAX, quantile_levels=QUANTILES)
            for f, qi in zip(folds[i:i + 64], q):
                arr = qi.numpy()[0]                                  # (HMAX, K)
                rows += forecast_rows(f, "chronos2", "oni" if use_oni else "none",
                                      {h: arr[h - 1] for h in HORIZONS})
    return rows


def run_timesfm(folds: list[Fold], use_oni: bool) -> list[dict]:
    import timesfm

    hf = CFG["models"]["tsfm"]["timesfm"]
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(hf["hf_id"], revision=hf.get("revision"))
    model.compile(timesfm.ForecastConfig(max_context=CONTEXT, max_horizon=HMAX, normalize_inputs=True,
                                         use_continuous_quantile_head=True, force_flip_invariance=True,
                                         infer_is_positive=False, fix_quantile_crossing=True,
                                         return_backcast=use_oni))        # XReg path requires backcast
    ys = [clean_context(f.spi_hist) for f in folds]
    rows: list[dict] = []
    if not use_oni:
        _, qf = model.forecast(horizon=HMAX, inputs=ys)             # qf: (n, HMAX, 10): [mean, q0.1..q0.9]
        qf = np.asarray(qf)[:, :, 1:]
    else:
        covs = []
        for f, y in zip(folds, ys):
            o = oni_aligned(f, len(y))
            last = f.oni_hist.dropna()
            fill = float(last.iloc[-1]) if len(last) else 0.0       # ONI persistence over horizon
            o = np.where(np.isnan(o), fill, o)
            covs.append(list(o) + [fill] * HMAX)
        _, qf = model.forecast_with_covariates(inputs=[list(y) for y in ys],
                                               dynamic_numerical_covariates={"oni": covs},
                                               xreg_mode="xreg + timesfm")
        qf = np.asarray(qf)
        qf = qf[:, :, 1:] if qf.shape[-1] == len(QUANTILES) + 1 else qf
    for f, arr in zip(folds, qf):
        rows += forecast_rows(f, "timesfm", "oni" if use_oni else "none", {h: arr[h - 1] for h in HORIZONS})
    return rows


def run_timestral(folds: list[Fold], use_oni: bool) -> list[dict]:
    import torch
    from timestral import TimestralForecaster

    hf = CFG["models"]["tsfm"]["timestral"]
    model = TimestralForecaster.from_pretrained(hf["hf_id"], revision=hf.get("revision"), device="cpu")
    ys = [clean_context(f.spi_hist) for f in folds]
    T = max(len(y) for y in ys)
    ctx = np.full((len(folds), T), np.nan, dtype=np.float32)            # left-pad with NaN (= missing)
    for i, y in enumerate(ys):
        ctx[i, T - len(y):] = y
    cov = None
    if use_oni:
        cov = np.full((len(folds), 1, T), np.nan, dtype=np.float32)     # past-only covariate (native)
        for i, (f, y) in enumerate(zip(folds, ys)):
            o = oni_aligned(f, len(y))
            assert np.isnan(o[-1]), "ONI at origin must be unknown"
            cov[i, 0, T - len(y):] = o
    rows: list[dict] = []
    for i in range(0, len(folds), 32):
        fc = model.forecast(ctx[i:i + 32], prediction_length=HMAX, clip_nonnegative=False,
                            past_covariates=None if cov is None else cov[i:i + 32])
        lv = np.array(fc.quantile_levels)
        idx = [int(np.argmin(np.abs(lv - q))) for q in QUANTILES]
        assert np.allclose(lv[idx], QUANTILES, atol=1e-6), "quantile levels do not match config"
        arr = fc.quantiles.numpy()[:, 0][:, :, idx]                      # (B, HMAX, K)
        for f, a in zip(folds[i:i + 32], arr):
            rows += forecast_rows(f, "timestral", "oni" if use_oni else "none", {h: a[h - 1] for h in HORIZONS})
    return rows


RUNNERS = {"chronos2": run_chronos2, "timesfm": run_timesfm, "timestral": run_timestral}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=RUNNERS, required=True)
    ap.add_argument("--event", default="E2015")
    ap.add_argument("--oni", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="synthetic data, 2 regions, writes nothing")
    a = ap.parse_args()
    if a.smoke:
        folds = make_folds(_synthetic_monthly(), "E2015")
        rows = RUNNERS[a.model](folds, a.oni)
        df = pd.DataFrame(rows)
        assert len(df) == len(folds) * len(HORIZONS), len(df)
        assert np.isfinite(df.filter(like="q0.").to_numpy()).all(), "non-finite quantiles"
        assert (df["q0.1"] <= df["q0.9"]).all()
        print(f"smoke OK: {a.model} oni={a.oni} rows={len(df)}")
        print(df.head(3).round(2).to_string(index=False))
        return
    folds = make_folds(load_monthly(event=a.event), a.event)
    rows = RUNNERS[a.model](folds, a.oni)
    run = "oni" if a.oni else "none"
    out = ROOT / "results" / "forecasts" / f"{a.model}_{a.event}_{run}.parquet"
    save_forecasts(rows, out)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
