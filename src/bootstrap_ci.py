"""Block-bootstrap confidence intervals for skill vs climatology (and detection skill).

Usage:
    python src/bootstrap_ci.py results/forecasts/*_E2015_*.parquet results/forecasts/baselines_ml_E2015.parquet
    python src/bootstrap_ci.py FILES... --block 3 --reps 5000 --out results/scores

What is resampled
- The unit is the forecast ORIGIN MONTH. All regions of one origin stay together, because regions are
  strongly correlated within a month (a drought hits many regions at once).
- Origins are drawn in circular blocks of length --block (default 3), because neighbouring origins share
  rainfall months and are autocorrelated. --block 1 gives the plain (too optimistic) iid-origin bootstrap.
- Model and climatology are resampled TOGETHER (same origins), so the skill interval is paired.

Reported per (event, horizon, model, run)
- crps_skill, mae_skill = 1 - score_model / score_climatology, with 95% percentile interval and P(skill > 0)
- peirce = hit rate - false alarm rate (alarm if P(SPI <= -1) >= 0.5, as in score.py), with 95% interval
- auc = ROC AUC of P(SPI <= -1) (threshold-free discrimination, see score.py), with 95% interval, and
  auc_minus_clim = AUC of the model minus AUC of climatology on the same resampled origins (paired).
  AUC is not additive over origins, so it is recomputed from the case-level rows of each resample; it uses the
  same resampled origins as the CRPS intervals, so adding it does not change any other column.
- crps_skill_minus_ref: paired difference to a reference model (default lightgbm/none) with its 95% interval

Limits (state them): with ~11 origins per event the intervals are wide; the bootstrap cannot add independent
events. It describes sampling noise within one event, not how results would generalise to other El Ninos.
The seed comes from config/experiment.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from folds import CFG, MONTHLY_CSV, ROOT, load_monthly  # noqa: E402
import score as sc  # noqa: E402

ALARM = 0.5


def origin_sums(d: pd.DataFrame, origins: list[str]) -> dict[str, np.ndarray]:
    """Per-origin sums of everything needed to rebuild the metrics from a resample of origins."""
    g = d.groupby("origin")
    alarm = d["p_drought"] >= ALARM
    ev = d["is_drought"]
    cols = {
        "crps": g["crps"].sum(), "mae": g["abs_err"].sum(),
        "crps_c": g["crps_c"].sum(), "mae_c": g["abs_err_c"].sum(),
        "hit": (alarm & ev).groupby(d["origin"]).sum(), "ev": ev.groupby(d["origin"]).sum(),
        "fa": (alarm & ~ev).groupby(d["origin"]).sum(), "ne": (~ev).groupby(d["origin"]).sum(),
    }
    return {k: v.reindex(origins).fillna(0).to_numpy(float) for k, v in cols.items()}


def metrics(s: dict[str, np.ndarray], idx: np.ndarray) -> dict[str, np.ndarray]:
    t = {k: v[idx].sum(axis=1) for k, v in s.items()}
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"crps_skill": 1 - t["crps"] / t["crps_c"], "mae_skill": 1 - t["mae"] / t["mae_c"],
                "peirce": t["hit"] / t["ev"] - t["fa"] / t["ne"]}


def case_matrix(d: pd.DataFrame, origins: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """(origin x region) matrices of P(SPI <= -1) and the observed event, for case-level resampling."""
    p = d.pivot(index="origin", columns="region", values="p_drought").reindex(origins)
    y = d.pivot(index="origin", columns="region", values="is_drought").reindex(origins)
    if p.isna().any().any():
        raise ValueError("AUC bootstrap needs every region at every origin")
    return p.to_numpy(float), y.to_numpy(bool)


def auc_rows(p: np.ndarray, y: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """ROC AUC for each resample (row of idx); same Mann-Whitney formula as score.roc_auc. NaN if one class."""
    P = p[idx].reshape(len(idx), -1)
    Y = y[idx].reshape(len(idx), -1)
    r = rankdata(P, axis=1)
    n1 = Y.sum(axis=1)
    n0 = Y.shape[1] - n1
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((n1 > 0) & (n0 > 0), ((r * Y).sum(axis=1) - n1 * (n1 + 1) / 2) / (n1 * n0), np.nan)


def block_indices(n: int, block: int, reps: int, rng: np.random.Generator) -> np.ndarray:
    nb = -(-n // block)
    starts = rng.integers(0, n, size=(reps, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return idx.reshape(reps, nb * block)[:, :n]


def ci(x: np.ndarray) -> tuple[float, float]:
    x = x[np.isfinite(x)]
    return (float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))) if len(x) else (np.nan, np.nan)


def run(paths: list[str], block: int, reps: int, ref: tuple[str, str], seed: int) -> pd.DataFrame:
    fc = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    df = sc.add_metrics(sc.attach_observed(fc, load_monthly(MONTHLY_CSV)))
    clim = df[df["model"] == "climatology"][["event", "region", "origin", "horizon", "crps", "abs_err"]]
    clim = clim.rename(columns={"crps": "crps_c", "abs_err": "abs_err_c"})
    rows = []
    for (event, h), cell in df.groupby(["event", "horizon"]):
        origins = sorted(cell["origin"].unique())
        rng = np.random.default_rng(seed)                 # same resamples for every model in the cell
        idx = block_indices(len(origins), block, reps, rng)
        full = np.arange(len(origins))[None, :]
        sums, cases = {}, {}
        for (model, run_), d in cell.groupby(["model", "run"]):
            cases[(model, run_)] = case_matrix(d, origins)
            if model == "climatology":
                continue
            d = d.merge(clim[(clim["event"] == event) & (clim["horizon"] == h)],
                        on=["event", "region", "origin", "horizon"], how="inner")
            sums[(model, run_)] = origin_sums(d, origins)
        ref_m = metrics(sums[ref], idx)["crps_skill"] if ref in sums else None
        for (model, run_), s in sums.items():
            point, boot = metrics(s, full), metrics(s, idx)
            row = {"event": event, "horizon": h, "model": model, "run": run_, "n_origins": len(origins),
                   "block": block, "reps": reps}
            for k in ("crps_skill", "mae_skill", "peirce"):
                lo, hi = ci(boot[k])
                row.update({k: point[k][0], f"{k}_lo": lo, f"{k}_hi": hi})
            row["p_crps_skill_gt0"] = float(np.mean(boot["crps_skill"] > 0))
            a_pt, a_bt = auc_rows(*cases[(model, run_)], full)[0], auc_rows(*cases[(model, run_)], idx)
            c_pt, c_bt = auc_rows(*cases[("climatology", "none")], full)[0], auc_rows(*cases[("climatology", "none")], idx)
            row.update({"auc": a_pt, "auc_lo": ci(a_bt)[0], "auc_hi": ci(a_bt)[1],
                        "auc_minus_clim": a_pt - c_pt, "auc_minus_clim_lo": ci(a_bt - c_bt)[0],
                        "auc_minus_clim_hi": ci(a_bt - c_bt)[1]})
            if ref_m is not None and (model, run_) != ref:
                lo, hi = ci(boot["crps_skill"] - ref_m)
                row.update({"crps_skill_minus_ref": point["crps_skill"][0] - metrics(sums[ref], full)["crps_skill"][0],
                            "minus_ref_lo": lo, "minus_ref_hi": hi})
            rows.append(row)
    return pd.DataFrame(rows)


def _check_against_score(res: pd.DataFrame, paths: list[str]) -> None:
    """Point estimates must equal score.py's skill (same cases, same formula)."""
    fc = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    df = sc.add_metrics(sc.attach_observed(fc, load_monthly(MONTHLY_CSV)))
    by = ["event", "horizon", "model", "run"]
    t = sc.add_skill(sc.summarize(df, by), by)
    m = res.merge(t[by + ["crps_skill", "mae_skill"]], on=by, suffixes=("", "_ref"))
    assert np.allclose(m["crps_skill"], m["crps_skill_ref"], atol=1e-9), "bootstrap point estimate != score.py"
    assert np.allclose(m["mae_skill"], m["mae_skill_ref"], atol=1e-9)
    t2 = sc.summarize(df, by)[by + ["auc"]]
    m2 = res.merge(t2, on=by, suffixes=("", "_ref"))
    assert np.allclose(m2["auc"], m2["auc_ref"], atol=1e-9, equal_nan=True), "bootstrap AUC != score.py"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--block", type=int, default=3)
    ap.add_argument("--reps", type=int, default=5000)
    ap.add_argument("--ref", default="lightgbm/none", help="model/run used for paired differences")
    ap.add_argument("--out", default=str(ROOT / "results" / "scores"))
    a = ap.parse_args()
    ref = tuple(a.ref.split("/"))
    res = run(a.files, a.block, a.reps, ref, CFG["seed"])
    _check_against_score(res, a.files)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ev = "_".join(sorted(res["event"].unique()))
    path = out / f"bootstrap_{ev}_block{a.block}.csv"
    res.to_csv(path, index=False)
    print(f"wrote {path} (block={a.block}, reps={a.reps}, seed={CFG['seed']}; point estimates match score.py)")
    show = res.copy()
    show["CRPS skill [95% CI]"] = show.apply(lambda r: f"{r.crps_skill:+.2f} [{r.crps_skill_lo:+.2f}, {r.crps_skill_hi:+.2f}]", axis=1)
    show["Peirce [95% CI]"] = show.apply(lambda r: f"{r.peirce:.2f} [{r.peirce_lo:.2f}, {r.peirce_hi:.2f}]", axis=1)
    show["AUC [95% CI]"] = show.apply(lambda r: f"{r.auc:.2f} [{r.auc_lo:.2f}, {r.auc_hi:.2f}]", axis=1)
    show["P(skill>0)"] = show["p_crps_skill_gt0"].round(2)
    print(show[["event", "horizon", "model", "run", "CRPS skill [95% CI]", "P(skill>0)", "Peirce [95% CI]", "AUC [95% CI]"]]
          .sort_values(["event", "horizon", "model", "run"]).to_string(index=False))


if __name__ == "__main__":
    main()
