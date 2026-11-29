"""Visual monitor for the data downloads (weather, ONI, PSA).

Usage:
    python src/monitor_downloads.py            # write results/download_status.html once
    python src/monitor_downloads.py --watch    # rewrite it every 10 s (Ctrl-C to stop)

Then open results/download_status.html in a browser; it auto-refreshes every 10 s.
Read-only: it only inspects data/raw/*, config/*.yaml and results/download_weather.log.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import subprocess
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WEATHER = ROOT / "data" / "raw" / "weather"
LOG = ROOT / "results" / "download_weather.log"
OUT = ROOT / "results" / "download_status.html"


def expected_points():
    reg = yaml.safe_load((ROOT / "config" / "regions.yaml").read_text())["regions"]
    return [(code, k) for code, info in reg.items() for k in range(len(info["points"]))]


def n_chunks() -> int:
    exp = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text())["data"]
    start = int(exp["weather_start"][:4])
    end = dt.date.today().year
    return -(-(end - start + 1) // exp["chunk_years"])


def running() -> bool:
    r = subprocess.run(["pgrep", "-f", "download_weather.py"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def parse_log():
    """Return (current_point, chunks_done_for_it, retries, rate_limits, last_lines)."""
    if not LOG.exists():
        return None, 0, 0, 0, []
    lines = LOG.read_text(errors="replace").splitlines()
    cur, done = None, 0
    for ln in lines:
        m = re.match(r"\[(\w+) p(\d+)\] [\d.-]+,[\d.-]+", ln)
        if m:
            cur, done = (m.group(1), int(m.group(2))), 0
        elif re.match(r"\s+\d{4}-\d\d-\d\d -> ", ln):
            done += 1
    retries = sum("retry" in ln for ln in lines)
    limits = sum("429" in ln for ln in lines)
    return cur, max(done - 1, 0), retries, limits, lines[-12:]


def bar(frac: float, cls: str) -> str:
    return f'<div class="bar"><div class="fill {cls}" style="width:{frac * 100:.0f}%"></div></div>'


def build() -> str:
    pts = expected_points()
    total_chunks = n_chunks()
    cur, cur_done, retries, limits, tail = parse_log()
    is_running = running()

    rows, done_n = [], 0
    mtimes = []
    for code, k in pts:
        f = WEATHER / f"{code}_p{k}.csv"
        if f.exists():
            done_n += 1
            mtimes.append(f.stat().st_mtime)
            n = sum(1 for _ in f.open()) - 1
            rows.append((code, k, 1.0, "done", f"{n:,} days"))
        elif cur == (code, k):
            frac = cur_done / total_chunks
            rows.append((code, k, frac, "active" if is_running else "stalled",
                         f"chunk {cur_done}/{total_chunks}"))
        else:
            rows.append((code, k, 0.0, "pending", ""))

    # Speed / ETA from the file modification times of finished points in this session.
    eta = "n/a"
    recent = sorted(mtimes)[-6:]
    if len(recent) >= 3 and is_running:
        per_pt = (recent[-1] - recent[0]) / (len(recent) - 1)
        left = len(pts) - done_n
        if per_pt > 0:
            eta = f"~{per_pt * left / 3600:.1f} h left (about {per_pt / 60:.1f} min per point)"

    oni = ROOT / "data" / "raw" / "oni" / "oni_monthly.csv"
    psa = ROOT / "data" / "raw" / "psa" / "palay_ecosystem.csv"
    manifest = WEATHER / "MANIFEST.json"
    other = [
        ("ONI", oni.exists(), f"{sum(1 for _ in oni.open()) - 1} months" if oni.exists() else "missing"),
        ("PSA palay by ecosystem", psa.exists(), f"{sum(1 for _ in psa.open()) - 1} rows" if psa.exists() else "missing"),
        ("Weather MANIFEST.json", manifest.exists(), "written" if manifest.exists() else "written only when all points finish"),
    ]

    status = "RUNNING" if is_running else ("COMPLETE" if done_n == len(pts) else "NOT RUNNING")
    status_cls = "active" if is_running else ("done" if done_n == len(pts) else "stalled")
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    point_html = "".join(
        f'<div class="pt {cls}"><span class="nm">{code} p{k}</span>{bar(frac, cls)}'
        f'<span class="sub">{html.escape(txt)}</span></div>'
        for code, k, frac, cls, txt in rows
    )
    other_html = "".join(
        f'<li class="{"done" if ok else "pending"}"><b>{n}</b> &mdash; {html.escape(t)}</li>' for n, ok, t in other
    )
    health = "ok" if limits == 0 else "warn"

    return f"""<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="10">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Download status</title>
<style>
:root{{--bg:#f6f7f9;--card:#fff;--fg:#1d2430;--mut:#6b7482;--done:#2e8b57;--active:#2f6fdd;--pending:#c9ced6;--stalled:#d9822b;--warn:#c0392b;--line:#e3e6ea}}
@media(prefers-color-scheme:dark){{:root{{--bg:#14171c;--card:#1d2128;--fg:#e8ebf0;--mut:#9aa3b1;--pending:#3a414c;--line:#2b313a}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}}
.wrap{{max-width:960px;margin:0 auto}} h1{{font-size:20px;margin:0 0 4px}} .mut{{color:var(--mut)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin:12px 0}}
.big{{font-size:28px;font-weight:600}} .badge{{padding:2px 8px;border-radius:99px;color:#fff;font-size:12px}}
.badge.active{{background:var(--active)}} .badge.done{{background:var(--done)}} .badge.stalled{{background:var(--stalled)}}
.bar{{height:8px;background:var(--pending);border-radius:4px;overflow:hidden}} .fill{{height:100%}}
.fill.done{{background:var(--done)}} .fill.active{{background:var(--active)}} .fill.stalled{{background:var(--stalled)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}}
.pt{{padding:6px 8px;border:1px solid var(--line);border-radius:8px}} .nm{{font-weight:600;font-size:12px}}
.sub{{display:block;font-size:11px;color:var(--mut);min-height:14px;margin-top:3px}}
ul{{margin:0;padding-left:18px}} li.done b{{color:var(--done)}} li.pending b{{color:var(--mut)}}
.kpi{{display:flex;gap:24px;flex-wrap:wrap}} .kpi div span{{display:block;color:var(--mut);font-size:12px}}
.warn{{color:var(--warn);font-weight:600}} pre{{margin:0;white-space:pre-wrap;font-size:12px;color:var(--mut)}}
</style></head><body><div class="wrap">
<h1>Data download status</h1><div class="mut">Updated {now} &middot; auto-refresh every 10 s</div>
<div class="card"><span class="badge {status_cls}">{status}</span>
<div class="big">{done_n} / {len(pts)} weather points</div>{bar(done_n / len(pts), "done")}
<div class="kpi" style="margin-top:10px">
<div><span>ETA</span>{html.escape(eta)}</div>
<div><span>Retries logged</span>{retries}</div>
<div><span>Rate-limit (429) hits</span><b class="{'warn' if health == 'warn' else ''}">{limits}</b></div></div></div>
<div class="card"><b>Other datasets</b><ul>{other_html}</ul></div>
<div class="card"><b>ERA5 points</b> <span class="mut">(green done, blue downloading, orange stalled, grey pending)</span>
<div class="grid" style="margin-top:8px">{point_html}</div></div>
<div class="card"><b>Last log lines</b><pre>{html.escape(chr(10).join(tail)) or 'no log yet'}</pre></div>
</div></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    while True:
        OUT.write_text(build())
        print(f"wrote {OUT} at {dt.datetime.now():%H:%M:%S}")
        if not args.watch:
            break
        time.sleep(10)


if __name__ == "__main__":
    main()
