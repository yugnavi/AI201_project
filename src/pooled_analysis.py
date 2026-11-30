"""Pooled skill across Super El Nino events, and the ONI effect (+ONI minus univariate), with block-bootstrap CIs.

Usage:
    python src/pooled_analysis.py --events E2015 E1997 [--reps 5000] [--block 3] [--out results/scores_extra]

Files are taken from results/forecasts: baselines_ml_<EV>.parquet, <model>_<EV>_<run>.parquet.

Method (extends bootstrap_ci.py, same conventions)
- Unit = forecast origin month; all regions of an origin stay together; circular blocks of --block origins.
- POOLED = the listed events together. Origins are resampled WITHIN each event (stratified), so every event keeps its
  own weight; metrics are rebuilt from summed per-origin totals (so pooled skill = 1 - total CRPS / total CRPS_clim).
- Model, +ONI variant and climatology are resampled with the SAME origins, so differences are paired.
- ONI effect for a model = crps_skill(+ONI) - crps_skill(univariate). Positive = ONI helps. Reported per event and pooled.

Limits: two events are still two events. The pooled interval describes sampling noise over origins within those events;
it does not say the result generalises to other El Ninos. Report per-event numbers next to the pooled one, and say when
the sign differs between events.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import CFG, MONTHLY_CSV, ROOT, load_monthly  # noqa: E402
import score as sc  # noqa: E402
from bootstrap_ci import block_indices, ci, origin_sums  # noqa: E402

MODELS = ["persistence", "lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]
ONI_PAIRS = ["lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]


def load(events: list[str]) -> pd.DataFrame:
    fdir = ROOT / "results" / "forecasts"
    paths = []
    for ev in events:
        paths += [fdir / f"baselines_ml_{ev}.parquet"] + sorted(fdir.glob(f"*_{ev}_*.parquet"))
    paths = sorted(set(paths))
    fc = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    fc = fc[fc["event"].isin(events)]
    return sc.add_metrics(sc.attach_observed(fc, load_monthly(MONTHLY_CSV)))


def cell_sums(df: pd.DataFrame, event: str, h: int) -> tuple[list[str], dict]:
    cell = df[(df["event"] == event) & (df["horizon"] == h)]
    clim = cell[cell["model"] == "climatology"][["region", "origin", "crps", "abs_err"]]
    clim = clim.rename(columns={"crps": "crps_c", "abs_err": "abs_err_c"})
    origins = sorted(cell["origin"].unique())
    out = {}
    for (model, run), d in cell.groupby(["model", "run"]):
        if model == "climatology":
            continue
        d = d.merge(clim, on=["region", "origin"], how="inner")
        out[(model, run)] = origin_sums(d, origins)
    return origins, out


def totals(sums: dict, idxs: dict) -> dict[str, np.ndarray]:
    """sums: {event: {key: arrays}}, idxs: {event: (reps, n) resample}; returns summed totals over events, per rep."""
    tot = {}
    for ev, s in sums.items():
        for k, v in s.items():
            t = v[idxs[ev]].sum(axis=1)
            tot[k] = tot.get(k, 0) + t
    return tot


def skills(t: dict) -> dict:
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"crps_skill": 1 - t["crps"] / t["crps_c"],
                "peirce": t["hit"] / t["ev"] - t["fa"] / t["ne"]}


def run(df: pd.DataFrame, events: list[str], block: int, reps: int, seed: int):
    skill_rows, oni_rows = [], []
    for h in sorted(df["horizon"].unique()):
        per_event = {ev: cell_sums(df, ev, h) for ev in events}
        groups = {ev: [ev] for ev in events}
        if len(events) > 1:
            groups["POOLED"] = events
        for gname, evs in groups.items():
            rng = np.random.default_rng(seed)
            idxs = {ev: block_indices(len(per_event[ev][0]), block, reps, rng) for ev in evs}
            full = {ev: np.arange(len(per_event[ev][0]))[None, :] for ev in evs}
            keys = set.intersection(*[set(per_event[ev][1]) for ev in evs])
            res = {}
            for k in sorted(keys):
                per = {ev: {kk: vv for kk, vv in per_event[ev][1][k].items()} for ev in evs}
                point = {m: v[0] for m, v in skills(totals(per, full)).items()}
                boot = skills(totals(per, idxs))
                res[k] = (point, boot)
                lo, hi = ci(boot["crps_skill"])
                plo, phi = ci(boot["peirce"])
                skill_rows.append({"group": gname, "horizon": h, "model": k[0], "run": k[1],
                                   "n_origins": sum(len(per_event[ev][0]) for ev in evs),
                                   "crps_skill": point["crps_skill"], "lo": lo, "hi": hi,
                                   "peirce": point["peirce"], "peirce_lo": plo, "peirce_hi": phi,
                                   "p_gt0": float(np.mean(boot["crps_skill"] > 0))})
            for m in ONI_PAIRS:
                if (m, "none") in res and (m, "oni") in res:
                    d_point = res[(m, "oni")][0]["crps_skill"] - res[(m, "none")][0]["crps_skill"]
                    d_boot = res[(m, "oni")][1]["crps_skill"] - res[(m, "none")][1]["crps_skill"]
                    lo, hi = ci(d_boot)
                    oni_rows.append({"group": gname, "horizon": h, "model": m, "oni_effect": d_point,
                                     "lo": lo, "hi": hi, "p_oni_helps": float(np.mean(d_boot > 0))})
    return pd.DataFrame(skill_rows), pd.DataFrame(oni_rows)


def by_region(df: pd.DataFrame, events: list[str]) -> pd.DataFrame:
    d = df[df["event"].isin(events)].copy()
    d["event"] = "POOLED"
    t = sc.summarize(d, ["event", "region", "horizon", "model", "run"])
    return sc.add_skill(t, ["event", "region", "horizon", "model", "run"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", nargs="+", default=["E2015", "E1997"])
    ap.add_argument("--reps", type=int, default=5000)
    ap.add_argument("--block", type=int, default=3)
    ap.add_argument("--out", default=str(ROOT / "results" / "scores_extra"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = load(a.events)
    tag = "_".join(a.events)
    sk, oni = run(df, a.events, a.block, a.reps, CFG["seed"])
    sk.to_csv(out / f"pooled_skill_{tag}.csv", index=False)
    oni.to_csv(out / f"oni_effect_{tag}.csv", index=False)
    br = by_region(df, a.events)
    br.to_csv(out / f"pooled_by_region_{tag}.csv", index=False)

    # region-level ONI effect: in how many regions does +ONI beat univariate (CRPS)?
    piv = br.pivot_table(index=["region", "horizon", "model"], columns="run", values="crps_skill").reset_index()
    piv = piv.dropna(subset=["none", "oni"])
    piv["oni_effect"] = piv["oni"] - piv["none"]
    cnt = piv.groupby(["horizon", "model"])["oni_effect"].agg(regions="size",
                                                               regions_oni_helps=lambda s: int((s > 0).sum()),
                                                               median_effect="median").reset_index()
    cnt.to_csv(out / f"oni_effect_by_region_{tag}.csv", index=False)

    f = lambda r: f"{r['crps_skill']:+.2f} [{r['lo']:+.2f},{r['hi']:+.2f}]"
    sk["cell"] = sk.apply(f, axis=1)
    pd.set_option("display.width", 220)
    for h in sorted(sk["horizon"].unique()):
        w = sk[(sk["horizon"] == h) & sk["model"].isin(MODELS)].copy()
        w["mr"] = w["model"] + "/" + w["run"]
        print(f"\n== CRPS skill vs climatology, horizon {h}")
        print(w.pivot(index="mr", columns="group", values="cell")[a.events + (["POOLED"] if len(a.events) > 1 else [])].to_string())
    oni["cell"] = oni.apply(lambda r: f"{r['oni_effect']:+.2f} [{r['lo']:+.2f},{r['hi']:+.2f}]", axis=1)
    for h in sorted(oni["horizon"].unique()):
        w = oni[oni["horizon"] == h]
        print(f"\n== ONI effect (skill(+ONI) - skill(uni)), horizon {h}; positive = ONI helps")
        print(w.pivot(index="model", columns="group", values="cell")[a.events + (["POOLED"] if len(a.events) > 1 else [])].to_string())
    print("\n== regions where +ONI beats univariate (pooled events)\n", cnt.to_string(index=False))
    print(f"\nwrote {out}/pooled_skill_{tag}.csv, oni_effect_{tag}.csv, pooled_by_region_{tag}.csv, oni_effect_by_region_{tag}.csv")


if __name__ == "__main__":
    main()
