"""Build paper/tab_live.tex and paper/tab_exposure.tex from the FROZEN live forecast.

Reads results/live_forecast_2026-10.csv (never writes to it) and results/exposure_2026-10.csv
(made by src/exposure.py). Refuses to run if the forecast file's SHA-256 differs from results/LIVE_MANIFEST.json.
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FC = ROOT / "results" / "live_forecast_2026-10.csv"
man = json.loads((ROOT / "results" / "LIVE_MANIFEST.json").read_text())
h = hashlib.sha256(FC.read_bytes()).hexdigest()
assert h == man["forecast_file"]["results/live_forecast_2026-10.csv"], "frozen forecast file has changed"

d = pd.read_csv(FC)
NAMES = {"climatology": "Climatology", "persistence": "Persistence", "lightgbm": "LightGBM", "random_forest": "Random forest",
         "chronos2": "Chronos-2", "timesfm": "TimesFM 2.5", "timestral": "Timestral"}
ORDER = ["climatology", "persistence", "lightgbm", "random_forest", "chronos2", "timesfm", "timestral"]

# ---- Table: forecast by model and month
rows = []
for m in ORDER:
    for run in ("none", "oni"):
        x = d[(d.model == m) & (d.run == run)]
        if x.empty:
            continue
        cells = []
        for hz in (1, 2, 3):
            y = x[x.horizon == hz]
            cells.append(f"{y.p_drought.mean():.2f} & {(y.p_drought >= 0.5).sum()}")
        rows.append(f"{NAMES[m]} & {'SPI + ONI' if run == 'oni' else 'SPI'} & " + " & ".join(cells) + r" \\ \hline")
tab = r"""\begin{table}[t]
\caption{Live forecast, mean $P(\text{SPI-3}\le -1)$ over the 17 regions and number of regions with $P\ge 0.5$, by target month}
\label{tab:live}
\centering\small
\renewcommand{\arraystretch}{1.1}
\begin{adjustbox}{max width=\columnwidth}
\begin{tabular}{|l|l|cc|cc|cc|}
\hline
 & & \multicolumn{2}{c|}{Nov 2026} & \multicolumn{2}{c|}{Dec 2026} & \multicolumn{2}{c|}{Jan 2027} \\ \hline
\textbf{Model} & \textbf{Run} & $\bar P$ & $n$ & $\bar P$ & $n$ & $\bar P$ & $n$ \\ \hline
""" + "\n".join(rows) + "\n" + r"""\end{tabular}
\end{adjustbox}
\end{table}
"""
(ROOT / "paper" / "tab_live.tex").write_text(tab)

# ---- Table: exposure
e = pd.read_csv(ROOT / "results" / "exposure_2026-10.csv")
e = e[e.exposure_index.notna()].sort_values("exposure_index", ascending=False)
rows = []
for r in e.itertuples():
    reg = str(r.region).replace("_", r"\_")
    rows.append(f"{int(r.rank_index)} & {reg} & {r.p_drought:.2f} & {r.p_min_all_models:.2f}--{r.p_max_all_models:.2f} & "
                f"{r.p_climatology:.2f} & {r.rainfed_share * 100:.0f} & {r.exposure_index:.3f} & {int(r.rank_volume)} \\\\ \\hline")
tab = r"""\begin{table}[t]
\caption{Exposure of rainfed palay to forecast drought, November 2026 to January 2027}
\label{tab:exposure}
\centering\small
\renewcommand{\arraystretch}{1.1}
\begin{adjustbox}{max width=\columnwidth}
\begin{tabular}{|r|l|c|c|c|r|c|r|}
\hline
\textbf{Rank} & \textbf{Region} & $P$ & \textbf{Range} & \textbf{Clim.} & \textbf{Rain.\ \%} & \textbf{Index} & \textbf{Vol.\ rank} \\ \hline
""" + "\n".join(rows) + "\n" + r"""\end{tabular}
\end{adjustbox}
\end{table}
"""
(ROOT / "paper" / "tab_exposure.tex").write_text(tab)
print("wrote tab_live.tex and tab_exposure.tex; forecast hash verified", h[:8])
