"""Pipeline architecture diagram for the paper (vector PDF + PNG). Every label comes from the code and config of this repo.

    .venv/bin/python paper/make_pipeline_figure.py
Writes paper/figures/fig_pipeline.pdf and .png
"""
import textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle, FancyArrowPatch, Ellipse

OUT = Path(__file__).resolve().parent / "figures"
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "pdf.fonttype": 42})
INK, MUTED, LINE, ACC, ACC_L = "#1b1b1b", "#555555", "#3a3a3a", "#1f4e79", "#e8eef5"
GRAY_L = "#f2f2f2"

fig, ax = plt.subplots(figsize=(7.16, 5.5))
ax.set_xlim(0, 71.6); ax.set_ylim(0, 55); ax.axis("off")
fig.subplots_adjust(0, 0, 1, 1)
def wrap(s, n): return "\n".join(textwrap.wrap(s, n))

NW, PITCH, X0 = 10.2, 11.6, 6.0          # node width, column pitch, centre of column 0
cx = lambda k: X0 + k * PITCH
L1Y, L2Y = 33.3, 12.8                      # lane centres

def arrow(p, q, **kw):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6.5, color=LINE, lw=0.8, shrinkA=0, shrinkB=0, **kw))
def path(pts, head=True):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=LINE, lw=0.8, solid_capstyle="butt") if not head else \
        ax.plot(xs[:-1], ys[:-1], color=LINE, lw=0.8, solid_capstyle="butt")
    if head:
        arrow(pts[-2], pts[-1])

def ic_cloud(x, y):
    for dx, r in [(-1.4, 1.1), (0, 1.5), (1.5, 1.0)]:
        ax.add_patch(Circle((x + dx, y), r, color=ACC, lw=0))
    ax.add_patch(Rectangle((x - 2.4, y - 1.2), 4.9, 1.2, color=ACC, lw=0))
def ic_wave(x, y):
    import numpy as np
    t = np.linspace(-2.4, 2.4, 60); ax.plot(x + t, y + 0.9 * np.sin(t * 1.9), color=ACC, lw=1.1)
    ax.plot([x - 2.4, x + 2.4], [y - 1.4, y - 1.4], color=ACC, lw=0.5)
def ic_table(x, y):
    ax.add_patch(Rectangle((x - 2, y - 1.4), 4, 2.8, fc="none", ec=ACC, lw=0.8))
    ax.plot([x - 2, x + 2], [y, y], color=ACC, lw=0.6); ax.plot([x, x], [y - 1.4, y + 1.4], color=ACC, lw=0.6)
def ic_cyl(x, y, col=LINE):
    ax.add_patch(Rectangle((x - 1.6, y - 1.3), 3.2, 2.6, fc="white", ec="none"))
    ax.plot([x - 1.6, x - 1.6], [y - 1.3, y + 1.3], color=col, lw=0.8); ax.plot([x + 1.6, x + 1.6], [y - 1.3, y + 1.3], color=col, lw=0.8)
    ax.add_patch(Ellipse((x, y + 1.3), 3.2, 1.2, fc="white", ec=col, lw=0.8))
    ax.add_patch(Ellipse((x, y - 1.3), 3.2, 1.2, fc="none", ec=col, lw=0.8, zorder=1)); ax.add_patch(Rectangle((x - 1.7, y - 1.3), 3.4, 1.3, fc="white", ec="none", zorder=0))
def ic_gear(x, y, col=LINE):
    import numpy as np
    for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
        ax.add_patch(Circle((x + 1.35 * np.cos(a), y + 1.35 * np.sin(a)), 0.38, color=col, lw=0))
    ax.add_patch(Circle((x, y), 1.1, fc="white", ec=col, lw=0.9)); ax.add_patch(Circle((x, y), 0.4, color=col, lw=0))

from matplotlib.transforms import Affine2D
def put_icon(fn, x, y, k=0.62):
    n_p, n_l = len(ax.patches), len(ax.lines)
    fn(x, y)
    tr = Affine2D().translate(-x, -y).scale(k).translate(x, y) + ax.transData
    for a in ax.patches[n_p:] + ax.lines[n_l:]:
        a.set_transform(tr)

def node(k, cy, title, body, script=None, icon=None, w=NW, h=12.0, kind="proc", badges=()):
    x = cx(k) - w / 2
    face, edge = {"proc": ("white", LINE), "src": (ACC_L, ACC), "out": (GRAY_L, LINE)}[kind]
    ax.add_patch(FancyBboxPatch((x, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.7", fc=face, ec=edge, lw=1.0 if kind != "out" else 1.3))
    yy = cy + h / 2 - 0.7
    if icon:
        put_icon(icon, cx(k), yy - 1.5); yy -= 3.6
    tl = textwrap.wrap(title, 17)
    ax.text(cx(k), yy, "\n".join(tl), ha="center", va="top", fontsize=6.5, fontweight="bold", color=INK, linespacing=1.1)
    yy -= 2.3 * len(tl) + 0.5
    if script:
        ax.text(cx(k), yy, script, ha="center", va="top", fontsize=4.8, family="DejaVu Sans Mono", color=MUTED, linespacing=1.25)
        yy -= 1.4 * (script.count("\n") + 1) + 0.6
    ax.text(cx(k), yy, wrap(body, 24), ha="center", va="top", fontsize=5.8, color=INK, linespacing=1.12)
    for j, b in enumerate(badges):
        bx = x + w - 1.2 - 2.6 * (len(badges) - 1 - j)
        ax.add_patch(Circle((bx, cy - h / 2), 1.15, fc=INK, ec="white", lw=0.8, zorder=6))
        ax.text(bx, cy - h / 2, b, ha="center", va="center", fontsize=4.6, color="white", fontweight="bold", zorder=7)
    return x, cy, w, h

ax.add_patch(Polygon([[0.4, 47.2], [69.6, 47.2], [71.2, 49.7], [69.6, 52.2], [0.4, 52.2]], fc="#d9d9d9", ec="none"))
for i, t in enumerate(["Leakage controls L1–L5", "Fixed settings, pinned model revisions", "Assertions and self-tests", "SHA-256 manifest (live run)"]):
    ax.text(0.4 + 69.0 * (i + 0.5) / 4, 49.7, t, ha="center", va="center", fontsize=6.3, color=INK, fontweight="bold")

era = node(0, 40.9, "ERA5 daily weather", "43 points, 1940-01-01 to 2026-11-22", icon=ic_cloud, kind="src", h=12.0)
oni = node(0, 28.1, "NOAA CPC ONI", "monthly index, 1950 on", icon=ic_wave, kind="src", h=11.0)
mon = node(1, L1Y, "Monthly regional series", "17 regions: mean of 1 to 3 points; month kept if ≥ 90% of days; ONI joined", "build_monthly.py", ic_gear, h=17.0)
gate = node(2, L1Y, "Go / no-go gate", "no large gaps; SPI-3 ≤ −1 in most regions in 1997–98, 2015–16", "check_data.py", ic_gear, h=17.0)
spi = node(3, L1Y, "SPI-3 per window", "gamma fit on the 30 years before each window", "spi.py", ic_gear, h=17.0, badges=("L1",))
fold = node(4, L1Y, "Forecast folds", "17 regions × 11 origins = 187 cases per horizon; SPI-3 to t, ONI to t−1; targets t+1 to t+3", "folds.py", ic_gear, h=17.0, badges=("L3", "L2"))
mod = node(5, L1Y, "7 models × 2 runs", "climatology, persistence; LightGBM, random forest; Chronos-2, TimesFM 2.5, Timestral; SPI only and with ONI", "baselines_ml.py\nrun_tsfm.py", ic_cyl, h=17.0, badges=("L4",))
# sources -> monthly
for s in (era, oni):
    sx, sy = s[0] + s[2], s[1]
    path([(sx, sy), (cx(0) + NW / 2 + 0.6, sy), (cx(0) + NW / 2 + 0.6, L1Y), (cx(1) - NW / 2 - 0.0, L1Y)][:3], head=False)
arrow((cx(0) + NW / 2 + 0.6, L1Y), (cx(1) - NW / 2, L1Y))
for a, b in [(1, 2), (2, 3), (3, 4), (4, 5)]:
    arrow((cx(a) + NW / 2, L1Y), (cx(b) - NW / 2, L1Y))

psa = node(0, L2Y, "PSA palay data", "irrigated and rainfed production by province, quarter", icon=ic_table, kind="src", h=15.2)
reg = node(1, L2Y, "PSA to regions", "provinces summed to 17 regions; rainfed share 2021–25", "build_psa_regions.py", ic_gear, h=15.2)
exp = node(2, L2Y, "Exposure table", "P(drought) × rainfed share, ranked by region", "exposure.py", ic_cyl, kind="out", h=15.2)
liv = node(3, L2Y, "Live forecast", "origin 2026-10; Nov 2026 to Jan 2027; frozen", "live_forecast.py", ic_cyl, kind="out", h=15.2, badges=("L5",))
bt = node(4, L2Y, "Backtest results", "skill, ONI effect, calibration, detection, regions", None, ic_cyl, kind="out", h=15.2)
sco = node(5, L2Y, "Scoring", "9 quantiles → CRPS, MAE, skill; hit, false alarm, Peirce, ROC AUC, Brier; block bootstrap", "score.py\nbootstrap_ci.py", ic_gear, h=15.2)
arrow((cx(0) + NW / 2, L2Y), (cx(1) - NW / 2, L2Y))
arrow((cx(1) + NW / 2, L2Y), (cx(2) - NW / 2, L2Y))
arrow((cx(3) - NW / 2, L2Y), (cx(2) + NW / 2, L2Y))
arrow((cx(5) - NW / 2, L2Y), (cx(4) + NW / 2, L2Y))
# models -> scoring (straight down) and models -> live forecast (elbow)
arrow((cx(5) + 2.0, L1Y - 8.5), (cx(5) + 2.0, L2Y + 7.6))
path([(cx(5) - 2.8, L1Y - 8.5), (cx(5) - 2.8, 22.6), (cx(3), 22.6), (cx(3), L2Y + 7.6)])
ax.text(cx(4) + 0.4, 22.0, "live origin: data to 2026-10", ha="center", va="top", fontsize=5.0, color=MUTED, style="italic")

phases = ["Acquire", "Prepare", "Index", "Forecast", "Score", "Deliver"]
pw = 69.8 / 6
for i, t in enumerate(phases):
    x = 0.4 + i * pw
    ax.add_patch(Polygon([[x, 0.4], [x + pw - 1.2, 0.4], [x + pw, 2.3], [x + pw - 1.2, 4.2], [x, 4.2], [x + 1.2, 2.3]], fc="#d9d9d9", ec="white", lw=0.8))
    ax.text(x + pw / 2 + 0.3, 2.3, t, ha="center", va="center", fontsize=6.6, fontweight="bold", color=INK)

fig.savefig(OUT / "fig_pipeline.pdf")
fig.savefig(OUT / "fig_pipeline.png", dpi=300)
print("wrote fig_pipeline.pdf/.png")
