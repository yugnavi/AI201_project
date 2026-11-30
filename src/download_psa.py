"""Download PSA palay production (irrigated vs rainfed, by province, by quarter) from OpenStat.

Table: "Palay and Corn: Volume of Production in Metric Tons by Ecosystem/Croptype,
        by Quarter, by Semester, by Region and by Province, 1987-2025"  (matrix 2E4EVCP0)
Web:   https://openstat.psa.gov.ph/PXWeb/pxweb/en/DB/DB__2E__CS/0012E4EVCP0.px/

Usage:
    python src/download_psa.py            # try the PXWeb API (path NOT yet verified)
    python src/download_psa.py --show     # print the table's variables and values only

If the API fails, download by hand (about 5 minutes):
    1. Open the web URL above.
    2. Ecosystem/Croptype: select ONLY "Palay Irrigated" and "Palay Rainfed"
       (all 6 at once exceeds the 100,000-cell limit).
    3. Geolocation: select all. Year: select all. Period: select Quarter 1-4 only.
    4. Choose "Comma delimited with heading" and save as data/raw/psa/palay_ecosystem.csv

Output: data/raw/psa/palay_ecosystem.csv
Caveats to handle later: province splits/merges (see the table's footnotes), revised quarters,
preliminary latest year.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "psa"
API = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2E/CS/0012E4EVCP0.px"


# Honest, identifying user agent (PSA documents the API as public/anonymous; limit 10 requests / 10 s).
HEADERS = {"User-Agent": "ai201-drought-research-script/0.1 (academic project; non-commercial)"}


def get_meta() -> dict:
    with urllib.request.urlopen(urllib.request.Request(API, headers=HEADERS), timeout=60) as r:
        return json.load(r)


def pick(var: dict, words: list[str]) -> list[str]:
    vals, texts = var["values"], var["valueTexts"]
    return [v for v, t in zip(vals, texts) if all(w.lower() in t.lower() for w in words)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--area", action="store_true",
                    help="download Area Harvested (0022E4EAHC0) to palay_area.csv instead of production")
    args = ap.parse_args()
    global API
    out_name = "palay_ecosystem.csv"
    if args.area:
        API = API.replace("0012E4EVCP0", "0022E4EAHC0")
        out_name = "palay_area.csv"
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        meta = get_meta()
    except Exception as e:
        print(f"API not reachable ({e}). Use the manual steps in this file's docstring.")
        return 1

    for v in meta["variables"]:
        print(f"- {v['code']}: {v['text']} ({len(v['values'])} values) e.g. {v['valueTexts'][:4]}")
    if args.show:
        return 0

    query = []
    for v in meta["variables"]:
        t = v["text"].lower()
        if "ecosystem" in t or "croptype" in t:
            sel = pick(v, ["palay", "irrigated"]) + pick(v, ["palay", "rainfed"])
        elif "period" in t:
            sel = [val for val, txt in zip(v["values"], v["valueTexts"]) if "quarter" in txt.lower()]
        else:
            sel = v["values"]  # all geolocations, all years
        if not sel:
            print(f"Could not select values for '{v['text']}'. Run --show and edit pick().")
            return 1
        query.append({"code": v["code"], "selection": {"filter": "item", "values": sel}})

    body = json.dumps({"query": query, "response": {"format": "csv"}}).encode()
    req = urllib.request.Request(API, data=body, headers={**HEADERS, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        (OUT / out_name).write_bytes(r.read())
    print(f"saved {OUT / out_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
