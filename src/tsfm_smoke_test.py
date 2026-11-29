"""One test forecast per TSFM, to confirm the environment works. NOT an evaluation.

Usage (run in each model's own venv):
    .venv-chronos/bin/python src/tsfm_smoke_test.py --model chronos2
    .venv-timesfm/bin/python src/tsfm_smoke_test.py --model timesfm

Forecasts SPI-3 for one region from a single origin inside the E2015 window, using only data up to
the origin (leakage rule 2) and an SPI reference that ends before the event window (rule 1).
Prints quantiles next to the observed SPI-3. One origin says nothing about skill.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spi import reference_for, spi  # noqa: E402

Q = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def get_series(region: str, event: str, origin: str) -> tuple[pd.Series, pd.Series]:
    exp = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())
    df = pd.read_csv(ROOT / "data" / "processed" / "region_monthly.csv")
    g = df[df.region == region].set_index("month")["precip_mm"]
    ref = reference_for(exp["events"][event]["origin_start"], exp["target"]["reference_years"])
    s = spi(g, exp["target"]["scale_months"], *ref).dropna()
    return s[:origin], s[origin:].iloc[1:4]  # context (<= origin), observed t+1..t+3


def run_chronos2(ctx: pd.Series, h: int) -> np.ndarray:
    from chronos import Chronos2Pipeline
    pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu")
    d = pd.DataFrame({"id": "r", "timestamp": pd.PeriodIndex(ctx.index, freq="M").to_timestamp(),
                      "target": ctx.values})
    out = pipe.predict_df(d, prediction_length=h, quantile_levels=Q, id_column="id",
                          timestamp_column="timestamp", target="target")
    return out[[str(q) if str(q) in out.columns else q for q in Q]].to_numpy()


def run_timesfm(ctx: pd.Series, h: int) -> np.ndarray:
    import timesfm
    m = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    m.compile(timesfm.ForecastConfig(max_context=1024, max_horizon=h, normalize_inputs=True,
                                     use_continuous_quantile_head=True, force_flip_invariance=True,
                                     infer_is_positive=False, fix_quantile_crossing=True))
    _, q = m.forecast(horizon=h, inputs=[ctx.values[-1024:].astype(float)])
    return np.asarray(q)[0, :, 1:10]  # column 0 = mean, 1..9 = quantiles 0.1..0.9


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["chronos2", "timesfm"])
    ap.add_argument("--region", default="R06")
    ap.add_argument("--event", default="E2015")
    ap.add_argument("--origin", default="2015-10")
    a = ap.parse_args()
    ctx, obs = get_series(a.region, a.event, a.origin)
    print(f"{a.model}: region {a.region}, origin {a.origin}, context {ctx.index[0]}..{ctx.index[-1]} ({len(ctx)} months)")
    pred = (run_chronos2 if a.model == "chronos2" else run_timesfm)(ctx, 3)
    tbl = pd.DataFrame(pred, columns=[f"q{q}" for q in Q], index=[f"t+{i}" for i in (1, 2, 3)])
    tbl["observed_spi3"] = obs.values
    print(tbl.round(2).to_string())


if __name__ == "__main__":
    main()
