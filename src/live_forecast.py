"""Frozen live forecast: Nov 2026 - Jan 2027 SPI-3 for every region (CLAUDE.md section 8, rule 5).

Steps
  1. Preflight: data must be complete through live.data_through (check_data = READY), no newer month is used,
     and no manifest exists yet (a frozen forecast is never overwritten).
  2. Models: climatology, persistence, LightGBM, random forest (base env, in-process) and
     Chronos-2 / TimesFM, each in its own venv via subprocess, univariate and +ONI.
     The LIVE "event" has one origin (= data_through); SPI reference = the 30 calendar years before it;
     ML is fitted on targets before the origin (same rule as the backtests); ONI up to t-1 only.
  3. Assemble results/live_forecast_2026-10.csv (region, target month, model, run, quantiles, P(SPI <= -1)).
  4. Write results/LIVE_MANIFEST.json: SHA-256 of the forecast, data, code and config, plus the git commit.

Usage
    .venv/bin/python src/live_forecast.py --dry-run     # everything except the final CSV + manifest
    .venv/bin/python src/live_forecast.py               # the real, frozen run (refuses to overwrite)
    .venv/bin/python src/live_forecast.py --assemble-only   # reuse existing LIVE parquet files
After the real run: publish the release BEFORE outcomes are known; never edit the frozen files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baselines_ml import run_event  # noqa: E402
from folds import (CFG, HORIZONS, LIVE_THROUGH, QCOLS, ROOT, load_monthly, make_folds,  # noqa: E402
                   save_forecasts)
from score import prob_below  # noqa: E402

FC_DIR = ROOT / "results" / "forecasts"
OUT_CSV = ROOT / "results" / f"live_forecast_{LIVE_THROUGH}.csv"
MANIFEST = ROOT / "results" / "LIVE_MANIFEST.json"
TSFM_PY = {"chronos2": ROOT / ".venv-chronos" / "bin" / "python",
           "timesfm": ROOT / ".venv-timesfm" / "bin" / "python",
           "timestral": ROOT / ".venv-timestral" / "bin" / "python"}
CODE_FILES = ["folds.py", "spi.py", "baselines_ml.py", "run_tsfm.py", "score.py", "live_forecast.py",
              "build_monthly.py", "check_data.py"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hashes(paths: list[Path]) -> dict[str, str]:
    return {str(p.relative_to(ROOT)): sha256(p) for p in sorted(paths) if p.is_file()}


def preflight(monthly: pd.DataFrame, force: bool, dry: bool) -> list[str]:
    if MANIFEST.exists() and not (force or dry):
        raise SystemExit(f"{MANIFEST.name} exists: the live forecast is frozen. Never overwrite it (rule 5).")
    last = pd.Period(LIVE_THROUGH, "M")
    assert monthly["month"].max() <= last, "data newer than live.data_through leaked in"
    regions = sorted(monthly["region"].unique())
    bad = []
    for r in regions:
        g = monthly[monthly["region"] == r].set_index("month")
        need = pd.period_range(last - 35, last, freq="M")
        if g["precip_mm"].reindex(need).isna().any():
            bad.append(r)
    if bad:
        raise SystemExit(f"Incomplete precipitation in the last 36 months through {last} for: {bad}")
    oni = monthly.dropna(subset=["oni"])["month"].max()
    if oni < last - 1:
        raise SystemExit(f"ONI ends {oni}; need at least {last - 1} (ONI at t-1)")
    return regions


def run_tsfm(model: str, run: str, dry: bool) -> Path:
    out = FC_DIR / f"{model}_LIVE_{run}.parquet"
    cmd = [str(TSFM_PY[model]), str(ROOT / "src" / "run_tsfm.py"), "--model", model, "--event", "LIVE"]
    if run == "oni":
        cmd.append("--oni")
    print("  $", " ".join(Path(c).name if i == 0 else c for i, c in enumerate(cmd)), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)
    assert out.exists(), out
    return out


def build_all(monthly: pd.DataFrame, dry: bool, skip_models: bool) -> list[Path]:
    files: list[Path] = []
    if not skip_models:
        print("baselines + LightGBM + random forest ...", flush=True)
        rows = run_event(monthly, "LIVE")
        p = FC_DIR / "baselines_ml_LIVE.parquet"
        save_forecasts(rows, p)
        files.append(p)
        for model in TSFM_PY:
            for run in ("none", "oni"):
                print(f"{model} {run} ...", flush=True)
                files.append(run_tsfm(model, run, dry))
    else:
        files = [FC_DIR / "baselines_ml_LIVE.parquet"] + [
            FC_DIR / f"{m}_LIVE_{r}.parquet" for m in TSFM_PY for r in ("none", "oni")]
        missing = [f for f in files if not f.exists()]
        if missing:
            raise SystemExit(f"--assemble-only but missing: {[m.name for m in missing]}")
    return files


def assemble(files: list[Path]) -> pd.DataFrame:
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    assert (df["event"] == "LIVE").all() and (df["origin"] == LIVE_THROUGH).all(), "non-live rows present"
    q = df[QCOLS].to_numpy(float)
    assert np.isfinite(q).all(), "non-finite quantiles"
    assert (np.diff(q, axis=1) >= -1e-9).all(), "quantiles not monotone"
    df["p_drought"] = prob_below(q).round(4)          # P(SPI <= -1), coarse, from 9 quantiles (see score.py)
    df = df.rename(columns={"origin": "data_through"}).drop(columns=["event"])
    cols = ["region", "data_through", "target_month", "horizon", "model", "run"] + QCOLS + ["p_drought"]
    return df[cols].sort_values(["region", "horizon", "model", "run"]).reset_index(drop=True)


def git_info() -> dict:
    def g(*a):
        r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    commit = g("rev-parse", "HEAD")
    return {"is_git_repo": commit is not None, "commit": commit,
            "dirty": bool(g("status", "--porcelain")) if commit else None}


def write_manifest(fc: pd.DataFrame, regions: list[str], model_files: list[Path]) -> dict:
    proc = ROOT / "data" / "processed"
    data_files = [proc / "region_monthly.csv", ROOT / "data" / "raw" / "oni" / "oni.ascii.txt",
                  ROOT / "data" / "raw" / "oni" / "oni_monthly.csv"] + \
        sorted((ROOT / "data" / "raw" / "weather").glob("*.csv"))
    m = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_through": LIVE_THROUGH,
        "target_months": sorted(fc["target_month"].unique().tolist()),
        "regions": regions,
        "regions_expected": 17,
        "partial_build": (proc / "PARTIAL.txt").exists(),
        "partial_note": (proc / "PARTIAL.txt").read_text().strip() if (proc / "PARTIAL.txt").exists() else None,
        "spi_reference": f"{pd.Period(LIVE_THROUGH, 'M').year - CFG['target']['reference_years']}-01 .. "
                         f"{pd.Period(LIVE_THROUGH, 'M').year - 1}-12",
        "models": sorted(fc["model"].unique().tolist()),
        "runs": sorted(fc["run"].unique().tolist()),
        "forecast_file": {str(OUT_CSV.relative_to(ROOT)): sha256(OUT_CSV)},
        "model_parquets": tree_hashes(model_files),
        "data_files": tree_hashes(data_files),
        "code_files": tree_hashes([ROOT / "src" / c for c in CODE_FILES]),
        "config_files": tree_hashes([ROOT / "config" / "experiment.yaml", ROOT / "config" / "regions.yaml"]),
        "git": git_info(),
        "env": {"python": platform.python_version(), "platform": platform.platform()},
        "notes": ["ERA5 months near the present may be revised (ERA5T); the data hash pins what was used.",
                  "Not an official warning. PAGASA is the authority.",
                  "TimesFM +ONI carries ONI(t-1) forward over the horizon (not a native past covariate)."],
    }
    MANIFEST.write_text(json.dumps(m, indent=2))
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="run models, write a preview CSV, no manifest")
    ap.add_argument("--assemble-only", action="store_true", help="reuse existing LIVE parquet files")
    ap.add_argument("--force-partial", action="store_true",
                    help="allow the freeze while PARTIAL.txt exists (regions missing); recorded in the manifest")
    a = ap.parse_args()

    monthly = load_monthly(event="LIVE")
    regions = preflight(monthly, force=False, dry=a.dry_run)
    partial = (ROOT / "data" / "processed" / "PARTIAL.txt").exists()
    if partial and not (a.dry_run or a.force_partial):
        raise SystemExit("data/processed/PARTIAL.txt exists: regions are missing. Finish the downloads, "
                         "or re-run with --force-partial to freeze on the regions available.")
    print(f"live origin {LIVE_THROUGH}; {len(regions)} regions: {regions}")
    folds = make_folds(monthly, "LIVE")                       # leakage asserts
    assert len(folds) == len(regions) and all(f.origin == pd.Period(LIVE_THROUGH, "M") for f in folds)

    files = build_all(monthly, a.dry_run, a.assemble_only)
    fc = assemble(files)
    exp_rows = len(regions) * len(HORIZONS)
    for (model, run), g in fc.groupby(["model", "run"]):
        if len(g) != exp_rows:
            print(f"  note: {model}/{run} has {len(g)} rows, expected {exp_rows}")

    if a.dry_run:
        prev = ROOT / "results" / f"live_forecast_{LIVE_THROUGH}.DRYRUN.csv"
        fc.to_csv(prev, index=False)
        print(f"dry run OK -> {prev} ({len(fc)} rows). No manifest written.")
        return
    fc.to_csv(OUT_CSV, index=False)
    m = write_manifest(fc, regions, files)
    print(f"wrote {OUT_CSV} ({len(fc)} rows)")
    print(f"wrote {MANIFEST}; forecast sha256 {list(m['forecast_file'].values())[0]}")
    if not m["git"]["is_git_repo"]:
        print("WARNING: not a git repo, so no commit is recorded. git init + commit, then publish the release.")
    print("Next: publish the frozen release BEFORE outcomes are known. Do not edit these files.")


if __name__ == "__main__":
    main()
