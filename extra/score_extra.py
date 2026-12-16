"""Score forecast files with the frozen src/score.py, including the extra event windows, into a SEPARATE folder.

    .venv/bin/python extra/score_extra.py results/forecasts/*.parquet --out results/scores_events
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extra"))
import run_extra  # noqa: F401,E402
import score  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "results" / "scores_events"
    files = [a for a in args if a.endswith(".parquet")]
    score.main(files, outdir=out)
