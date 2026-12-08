"""Scoring: MAE, CRPS, drought detection, skill vs climatology.

Reads forecast parquet files (schema in folds.py), joins observed SPI per event, writes tables.

Usage:
    python src/score.py results/forecasts/*.parquet          # real scoring
    python src/score.py --selftest

Definitions
- Point forecast = median (q0.5).
- CRPS approximated from the 9 quantiles: mean pinball loss * 2 over the quantile levels.
- P(SPI <= thr) is read off the quantile function by linear interpolation of the CDF
  (clipped to [0.05, 0.95] beyond the outer quantiles, so it is a coarse estimate).
- Detection event: observed SPI <= -1. Alarm: P(SPI <= -1) >= alarm_prob (default 0.5).
  hit rate = alarms / events; false alarm rate = alarms / non-events;
  Peirce (Hanssen-Kuipers) skill = hit rate - false alarm rate.
- ROC AUC of P(SPI <= -1) against the observed event: the probability that a randomly chosen drought case gets a
  higher forecast probability than a randomly chosen non-drought case (ties count half). 0.5 = no discrimination,
  1 = perfect. It does not depend on the alarm threshold. Because P is clipped to [0.05, 0.95], many confident
  forecasts tie at the ends, so AUC here measures ranking with coarse probabilities.
- Skill = 1 - score_model / score_climatology (MAE, CRPS). Positive = beats climatology.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import CFG, MONTHLY_CSV, QCOLS, QUANTILES, event_spi, load_monthly  # noqa: E402

THR = CFG["target"]["drought_threshold"]
ROOT = Path(__file__).resolve().parents[1]
QARR = np.array(QUANTILES)


def attach_observed(fc: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    """Add column `obs` = SPI at target_month, using the SAME event-specific reference as the fold."""
    parts = []
    for ev, g in fc.groupby("event"):
        spis = event_spi(monthly, ev)
        obs = {(r, str(p)): v for r, s in spis.items() for p, v in s.items()}
        g = g.copy()
        g["obs"] = [obs.get((r, t), np.nan) for r, t in zip(g["region"], g["target_month"])]
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def crps_from_quantiles(q: np.ndarray, obs: np.ndarray) -> np.ndarray:
    """q: (n, K) sorted quantiles at levels QARR; obs: (n,). Mean pinball loss * 2."""
    d = obs[:, None] - q
    pin = np.maximum(QARR * d, (QARR - 1) * d)
    return 2 * pin.mean(axis=1)


def prob_below(q: np.ndarray, thr: float = THR) -> np.ndarray:
    """P(X <= thr) by interpolating quantile levels over quantile values; clipped to the outer levels."""
    out = np.empty(len(q))
    for i, row in enumerate(q):
        out[i] = np.interp(thr, row, QARR, left=QARR[0] / 2, right=(1 + QARR[-1]) / 2)
    return out


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["obs"]).copy()
    q = df[QCOLS].to_numpy(float)
    df["abs_err"] = (df["obs"] - df["q0.5"]).abs()
    df["crps"] = crps_from_quantiles(q, df["obs"].to_numpy(float))
    df["p_drought"] = prob_below(q)
    df["is_drought"] = df["obs"] <= THR
    return df


def roc_auc(p: np.ndarray, y: np.ndarray) -> float:
    """ROC AUC via the Mann-Whitney U statistic (average ranks, so ties count half). NaN if only one class."""
    p, y = np.asarray(p, float), np.asarray(y, bool)
    n1 = int(y.sum())
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(p)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def detection(df: pd.DataFrame, alarm_prob: float = 0.5) -> pd.Series:
    alarm = df["p_drought"] >= alarm_prob
    ev = df["is_drought"]
    n_ev, n_ne = ev.sum(), (~ev).sum()
    hit = (alarm & ev).sum() / n_ev if n_ev else np.nan
    far = (alarm & ~ev).sum() / n_ne if n_ne else np.nan
    return pd.Series({"n": len(df), "n_events": int(n_ev), "hit_rate": hit, "false_alarm_rate": far,
                      "peirce": hit - far if n_ev and n_ne else np.nan,
                      "auc": roc_auc(df["p_drought"].to_numpy(), ev.to_numpy())})


def summarize(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    g = df.groupby(by)
    out = g.agg(n=("obs", "size"), mae=("abs_err", "mean"), crps=("crps", "mean")).reset_index()
    det = g.apply(detection, include_groups=False).reset_index().drop(columns=["n"])
    return out.merge(det, on=by)


def add_skill(tab: pd.DataFrame, keys: list[str], ref_model: str = "climatology") -> pd.DataFrame:
    """Skill vs climatology within the same (keys minus model/run) cell. Climatology is run-independent."""
    cell = [k for k in keys if k not in ("model", "run")]
    ref = tab[tab["model"] == ref_model].groupby(cell)[["mae", "crps"]].mean().add_suffix("_clim")
    tab = tab.join(ref, on=cell)
    tab["mae_skill"] = 1 - tab["mae"] / tab["mae_clim"]
    tab["crps_skill"] = 1 - tab["crps"] / tab["crps_clim"]
    return tab.drop(columns=["mae_clim", "crps_clim"])


def main(paths: list[str], outdir: Path = ROOT / "results" / "scores") -> None:
    fc = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    df = add_metrics(attach_observed(fc, load_monthly(MONTHLY_CSV)))
    outdir.mkdir(parents=True, exist_ok=True)
    for name, by in {"headline": ["event", "horizon", "model", "run"],
                     "by_region": ["event", "region", "horizon", "model", "run"]}.items():
        tab = add_skill(summarize(df, by), by)
        tab.to_csv(outdir / f"{name}.csv", index=False)
        print(f"wrote {outdir / (name + '.csv')} ({len(tab)} rows)")
    print(add_skill(summarize(df, ["event", "horizon", "model", "run"]), ["event", "horizon", "model", "run"])
          .round(3).to_string(index=False))


def _self_test() -> None:
    rng = np.random.default_rng(0)
    n = 4000
    obs = rng.normal(size=n)
    z = np.array([__import__("scipy.stats", fromlist=["norm"]).norm.ppf(q) for q in QUANTILES])
    good = np.tile(z, (n, 1))                                  # calibrated N(0,1)
    bad = np.tile(z + 2.0, (n, 1))                             # biased
    c_good = crps_from_quantiles(good, obs).mean()
    c_bad = crps_from_quantiles(bad, obs).mean()
    # exact CRPS of N(0,1) vs N(0,1) draws = 1/sqrt(pi) = 0.564; 9 quantiles (0.1-0.9) miss the tails -> a bit higher
    assert 0.55 < c_good < 0.67, c_good
    assert c_bad > c_good * 2
    p = prob_below(good)[0]
    assert abs(p - 0.1587) < 0.06, p                           # coarse interpolation, expected ~0.159
    def frame(qs):
        d = pd.DataFrame(qs, columns=QCOLS)
        d["obs"] = obs
        d["region"], d["horizon"], d["model"], d["run"], d["event"] = "A", 1, "m", "none", "E"
        return add_metrics(d)

    assert abs(detection(frame(good), 0.3)["peirce"]) < 1e-9      # constant forecast: no discrimination
    informed = (0.8 * obs + rng.normal(scale=0.6, size=n))[:, None] + 0.6 * z[None, :]
    d = detection(frame(informed), 0.5)
    assert d["peirce"] > 0.3, d
    # ROC AUC: no information -> 0.5; informative -> well above 0.5; reversed ranking -> 1 - AUC; perfect -> 1
    assert abs(detection(frame(good))["auc"] - 0.5) < 1e-9
    assert d["auc"] > 0.75, d
    y = obs <= THR
    assert abs(roc_auc(-obs, y) - 1.0) < 1e-12 and abs(roc_auc(obs, y)) < 1e-12
    pr = rng.random(n)
    assert abs(roc_auc(pr, y) + roc_auc(-pr, y) - 1.0) < 1e-12
    assert abs(roc_auc(np.array([0.1, 0.4, 0.35, 0.8]), np.array([0, 0, 1, 1])) - 0.75) < 1e-12   # textbook case
    assert np.isnan(roc_auc(pr, np.zeros(n, bool)))
    print("score self-test OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _self_test()
    else:
        main(sys.argv[1:])
