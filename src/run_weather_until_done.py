"""Keep re-running download_weather.py until every region point file exists.

Usage:
    python src/run_weather_until_done.py [--sleep-min 30] [--max-attempts 24]

* Waits for any already-running download_weather.py to exit first (never runs two at once).
* After each exit, if points are still missing, sleeps (default 30 min, lets Open-Meteo's
  rate limit recover) and starts it again. download_weather.py skips finished points.
* Output is appended to results/download_weather.log (the monitor page reads it);
  wrapper messages go to results/weather_wrapper.log.
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WEATHER = ROOT / "data" / "raw" / "weather"
LOG = ROOT / "results" / "download_weather.log"
WLOG = ROOT / "results" / "weather_wrapper.log"


def say(msg: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line, flush=True)
    with WLOG.open("a") as f:
        f.write(line + "\n")


def missing() -> list[str]:
    reg = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())["regions"]
    return [f"{c}_p{k}" for c, i in reg.items() for k in range(len(i["points"]))
            if not (WEATHER / f"{c}_p{k}.csv").exists()]


def downloader_running() -> bool:
    r = subprocess.run(["pgrep", "-f", "src/download_weather.py"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sleep-min", type=float, default=30)
    ap.add_argument("--max-attempts", type=int, default=24)
    a = ap.parse_args()
    attempts = 0
    while True:
        while downloader_running():
            time.sleep(30)
        left = missing()
        if not left and (WEATHER / "MANIFEST.json").exists():
            say("all points present and MANIFEST.json written - done")
            return 0
        if attempts >= a.max_attempts:
            say(f"giving up after {attempts} attempts; {len(left)} points missing: {left}")
            return 1
        attempts += 1
        say(f"attempt {attempts}/{a.max_attempts}: {len(left)} points missing; starting download_weather.py")
        with LOG.open("a") as f:
            rc = subprocess.call([sys.executable, "-u", str(ROOT / "src" / "download_weather.py")],
                                 stdout=f, stderr=subprocess.STDOUT, cwd=ROOT)
        left = missing()
        say(f"downloader exited with code {rc}; {len(left)} points still missing")
        if not left:
            continue  # loop once more to confirm the manifest was written
        say(f"sleeping {a.sleep_min:g} min before retrying")
        time.sleep(a.sleep_min * 60)


if __name__ == "__main__":
    raise SystemExit(main())
