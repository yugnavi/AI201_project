"""Pooled bootstrap (frozen src/pooled_analysis.py) over the five El Nino windows, including the two ONI baselines.
    .venv/bin/python extra/pooled_extra.py --events E2015 E1997 E2009 E2018 E2023 --out results/scores_extra_events
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extra"))
import run_extra  # noqa: F401,E402
import pooled_analysis as pa  # noqa: E402
import score as sc  # noqa: E402
from folds import MONTHLY_CSV, load_monthly  # noqa: E402


def load(events):
    fdir = ROOT / "results" / "forecasts"
    paths = []
    for ev in events:
        paths += [fdir / f"baselines_ml_{ev}.parquet", fdir / f"oni_baselines_{ev}.parquet"] + sorted(fdir.glob(f"*_{ev}_*.parquet"))
    fc = pd.concat([pd.read_parquet(p) for p in sorted(set(paths))], ignore_index=True)
    fc = fc[fc["event"].isin(events)]
    return sc.add_metrics(sc.attach_observed(fc, load_monthly(MONTHLY_CSV)))


pa.load = load
if __name__ == "__main__":
    pa.main()
