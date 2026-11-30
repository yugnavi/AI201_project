"""Calibration diagnostics for the backtest forecasts: Brier score, reliability, quantile coverage.

Usage:
    python src/calibration.py results/forecasts/*_E2015_*.parquet results/forecasts/*_E1997_*.parquet ...
    python src/calibration.py FILES... --out results/scores_extra

Diagnostics only. Nothing here feeds back into any model, setting or threshold (rules 4 and 5).

Outputs (per model, run, horizon; pooled over the events in FILES, and per event):
- brier: mean (p_drought - 1[SPI <= -1])^2, p_drought from score.prob_below (coarse: 9 quantiles, clipped to 0.05..0.95)
- brier_skill: 1 - brier / brier_climatology (same cases). Positive = better than climatology.
- mean_p vs obs_freq: does the model warn more often than droughts occur? (over-warning = mean_p > obs_freq)
- cover80: share of observations inside [q0.1, q0.9] (nominal 0.80); below: share below q0.5 (nominal 0.50), a bias check
- reliability table: forecast probability bins vs observed frequency (+ count)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import MONTHLY_CSV, QCOLS, ROOT, load_monthly  # noqa: E402
import score as sc  # noqa: E402

BINS = [0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0001]
BIN_LABELS = ["0-0.1", "0.1-0.3", "0.3-0.5", "0.5-0.7", "0.7-0.9", "0.9-1"]


def load(paths: list[str]) -> pd.DataFrame:
    fc = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    df = sc.add_metrics(sc.attach_observed(fc, load_monthly(MONTHLY_CSV)))
    df["y"] = df["is_drought"].astype(float)
    df["brier"] = (df["p_drought"] - df["y"]) ** 2
    df["in80"] = ((df["obs"] >= df["q0.1"]) & (df["obs"] <= df["q0.9"])).astype(float)
    df["below_med"] = (df["obs"] <= df["q0.5"]).astype(float)
    df["bias"] = df["q0.5"] - df["obs"]
    return df


def summary(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    t = df.groupby(by).agg(n=("y", "size"), n_drought=("y", "sum"), mean_p=("p_drought", "mean"),
                           obs_freq=("y", "mean"), brier=("brier", "mean"), cover80=("in80", "mean"),
                           below_med=("below_med", "mean"), bias_med=("bias", "mean")).reset_index()
    cell = [k for k in by if k not in ("model", "run")]
    ref = t[t["model"] == "climatology"].groupby(cell)["brier"].mean().rename("brier_clim")
    t = t.join(ref, on=cell)
    t["brier_skill"] = 1 - t["brier"] / t["brier_clim"]
    return t.drop(columns="brier_clim")


def reliability(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    d = df.copy()
    d["bin"] = pd.cut(d["p_drought"], BINS, labels=BIN_LABELS, right=False)
    t = d.groupby(by + ["bin"], observed=True).agg(n=("y", "size"), mean_p=("p_drought", "mean"),
                                                   obs_freq=("y", "mean")).reset_index()
    return t


def plot_reliability(df: pd.DataFrame, path: Path, horizons=(1, 3)) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = [("lightgbm", "none"), ("lightgbm", "oni"), ("chronos2", "none"), ("chronos2", "oni"),
              ("timesfm", "none"), ("timesfm", "oni")]
    fig, axes = plt.subplots(1, len(horizons), figsize=(5.2 * len(horizons), 4.6), sharey=True)
    for ax, h in zip(np.atleast_1d(axes), horizons):
        ax.plot([0, 1], [0, 1], color="0.6", lw=1, ls="--")
        for m, r in models:
            d = df[(df["model"] == m) & (df["run"] == r) & (df["horizon"] == h)]
            if d.empty:
                continue
            rel = reliability(d, [])
            rel = rel[rel["n"] >= 10]
            ax.plot(rel["mean_p"], rel["obs_freq"], marker="o", ms=4, lw=1.4,
                    ls="-" if r == "none" else "--", label=f"{m} {'+ONI' if r == 'oni' else 'uni'}")
        ax.set_title(f"Horizon {h} month{'s' if h > 1 else ''}")
        ax.set_xlabel("forecast P(SPI-3 <= -1)")
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    np.atleast_1d(axes)[0].set_ylabel("observed frequency")
    np.atleast_1d(axes)[-1].legend(fontsize=7, loc="upper left", frameon=False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "results" / "scores_extra"))
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = load(a.files)
    events = sorted(df["event"].unique())
    tag = a.tag or "_".join(events)
    df_all = df.copy()
    df_all["event"] = "POOLED"
    both = pd.concat([df, df_all], ignore_index=True)
    s = summary(both, ["event", "horizon", "model", "run"])
    s.to_csv(out / f"calibration_summary_{tag}.csv", index=False)
    reliability(both, ["event", "horizon", "model", "run"]).to_csv(out / f"reliability_{tag}.csv", index=False)
    plot_reliability(df_all, out / f"reliability_{tag}.png")
    show = s[s["event"] == "POOLED"].round(3)
    print(f"events: {events}; wrote {out}/calibration_summary_{tag}.csv, reliability_{tag}.csv, reliability_{tag}.png")
    print(show.drop(columns="event").to_string(index=False))


if __name__ == "__main__":
    main()
