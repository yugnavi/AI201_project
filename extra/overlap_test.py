"""Overlap test: how much 1-3 month skill appears when the rainfall has no real persistence.

Monthly rainfall is shuffled across years within each calendar month (seeded). This keeps the seasonal
cycle but removes year-to-year persistence. The frozen models are then run and scored as usual.

    .venv/bin/python extra/overlap_test.py --seeds 3
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extra"))
import run_extra  # noqa: F401,E402
import baselines_ml  # noqa: E402
import score  # noqa: E402
from folds import load_monthly  # noqa: E402


def shuffle(monthly: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    m = monthly.copy()
    for (r, mo), idx in m.groupby(["region", m["month"].dt.month]).groups.items():
        vals = m.loc[idx, "precip_mm"].values.copy()
        ok = ~np.isnan(vals)
        v = vals[ok]
        rng.shuffle(v)
        vals[ok] = v
        m.loc[idx, "precip_mm"] = vals
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--events", nargs="+", default=["E2015", "NEUTRAL"])
    a = ap.parse_args()
    base = load_monthly()
    out = []
    for ev in a.events:
        for seed in range(a.seeds):
            m = shuffle(base, 1000 + seed)
            rows = baselines_ml.run_event(m, ev)
            df = score.add_metrics(score.attach_observed(pd.DataFrame(rows), m))
            by = ["event", "horizon", "model", "run"]
            tab = score.add_skill(score.summarize(df, by), by)
            tab["seed"] = seed
            out.append(tab)
            print(ev, seed, "done", flush=True)
    res = pd.concat(out)
    res.to_csv(ROOT / "results" / "scores_extra" / "overlap_test.csv", index=False)
    sub = res[(res.run == "none") & res.model.isin(["persistence", "lightgbm", "random_forest"])]
    print(sub.groupby(["event", "model", "horizon"]).crps_skill.agg(["mean", "std"]).round(3))
