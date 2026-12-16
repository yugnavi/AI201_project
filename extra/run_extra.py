"""Run a frozen src/ script on the extra event windows without editing any frozen file.

    python extra/run_extra.py src/baselines_ml.py --event E2009
    .venv-chronos/bin/python extra/run_extra.py src/run_tsfm.py --model chronos2 --event E2009 [--oni]

The extra windows are injected into folds.CFG["events"] at run time, so src/ and config/ stay unchanged.
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import folds  # noqa: E402

EXTRA = {
    "E2009": {"label": "2009-10 El Nino", "origin_start": "2009-07", "origin_end": "2010-05", "essential": False},
    "E2018": {"label": "2018-19 weak El Nino", "origin_start": "2018-07", "origin_end": "2019-05", "essential": False},
    "E2023": {"label": "2023-24 El Nino", "origin_start": "2023-07", "origin_end": "2024-05", "essential": False},
    "RECENT": {"label": "Recent window after model releases", "origin_start": "2025-10", "origin_end": "2026-07", "essential": False},
}
folds.CFG["events"].update(EXTRA)

if __name__ == "__main__":
    script = sys.argv[1]
    sys.argv = [script] + sys.argv[2:]
    runpy.run_path(str(ROOT / script), run_name="__main__")
