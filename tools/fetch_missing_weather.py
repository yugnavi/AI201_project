"""Fetch the missing weather points from Open-Meteo (run on ANY computer/network; stdlib only, Python 3.8+).

    python fetch_missing_weather.py

Creates a folder  weather_out/  with files like  R09_p1.csv  (columns: date,precipitation_sum,temperature_2m_mean)
and a zip  weather_out.zip  to send back. Safe to stop and re-run: finished files are skipped.
If you see "429 Too Many Requests" the script waits and retries by itself; just leave it running.
Data: Open-Meteo Historical Weather API (ERA5), non-commercial use. Credit: Copernicus Climate Change Service.
"""
import csv, datetime as dt, io, os, time, urllib.parse, urllib.request, zipfile

API = "https://archive-api.open-meteo.com/v1/archive"
START = "1940-01-01"
END = "2026-11-22"            # fixed so every file ends on the same day (needs to cover 2026-10)
CHUNK_YEARS = 10
POINTS = [
    ("R09", 1, 7.83, 123.44),
    ("R09", 2, 8.59, 123.34),
    ("R10", 0, 8.48, 124.65),
    ("R10", 1, 8.16, 125.13),
    ("R11", 0, 7.07, 125.61),
    ("R11", 1, 7.45, 125.81),
    ("R12", 0, 6.5, 124.85),
    ("R12", 1, 7.01, 125.09),
    ("R13", 0, 8.95, 125.54),
    ("R13", 1, 9.78, 125.49),
    ("BARMM", 0, 7.22, 124.25),
    ("BARMM", 1, 8.0, 124.29),
]
OUT = "weather_out"


def fetch(lat, lon, s, e, tries=12):
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": s, "end_date": e,
                                "daily": "precipitation_sum,temperature_2m_mean", "models": "era5",
                                "timezone": "Asia/Manila", "format": "csv"})
    for a in range(tries):
        try:
            req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "ai201-drought-research-script/0.1 (academic, non-commercial)"})
            text = urllib.request.urlopen(req, timeout=120).read().decode("utf-8")
            table = text.split("\n\n")[-1]
            rows = list(csv.reader(io.StringIO(table)))
            head = [h.split(" (")[0] for h in rows[0]]
            assert head == ["time", "precipitation_sum", "temperature_2m_mean"], head
            return rows[1:]
        except Exception as ex:
            wait = (60 if "429" in str(ex) else 10) * (a + 1)
            print("   retry %d/%d: %s (waiting %ds)" % (a + 1, tries, ex, wait), flush=True)
            time.sleep(wait)
    raise SystemExit("gave up; re-run the script later (finished files are kept)")


def chunks():
    s, e = dt.date.fromisoformat(START), dt.date.fromisoformat(END)
    while s <= e:
        stop = min(dt.date(s.year + CHUNK_YEARS, 1, 1) - dt.timedelta(days=1), e)
        yield s.isoformat(), stop.isoformat()
        s = stop + dt.timedelta(days=1)


os.makedirs(OUT, exist_ok=True)
for code, k, lat, lon in POINTS:
    path = os.path.join(OUT, "%s_p%d.csv" % (code, k))
    if os.path.exists(path):
        print(code, k, "done already"); continue
    print(code, k, lat, lon, flush=True)
    seen, rows = set(), []
    for s, e in chunks():
        print("   ", s, "->", e, flush=True)
        for r in fetch(lat, lon, s, e):
            if r[0] not in seen:
                seen.add(r[0]); rows.append(r)
        time.sleep(8)
    with open(path + ".tmp", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "precipitation_sum", "temperature_2m_mean"]); w.writerows(rows)
    os.replace(path + ".tmp", path)
    print("   wrote", path, len(rows), "rows", flush=True)

with zipfile.ZipFile("weather_out.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for fn in sorted(os.listdir(OUT)):
        if fn.endswith(".csv"):
            z.write(os.path.join(OUT, fn), fn)
print("ALL DONE -> send weather_out.zip (%d files)" % len([f for f in os.listdir(OUT) if f.endswith(".csv")]))
