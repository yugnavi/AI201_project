#!/usr/bin/env python3
"""Methodology figure (hybrid publication and communication version), large-text layout.

Usage (from the repository root):
    .venv/bin/python diagrams/source/make_methodology_hybrid.py

Writes diagrams/methodology/hybrid/methodology_hybrid.{svg,pdf,png} and a grayscale QA preview.
Canvas is 11.0 x 9.0 in; 1 data unit = 1 inch.
"""
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import image as mpimg
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

D = Path(__file__).resolve().parents[1]
LOGOS = D / "source" / "assets" / "logos"
OUT = D / "methodology" / "hybrid"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "mathtext.default": "regular",
})

C = dict(src="#E8F1FA", prep="#F1F5F9", base="#FEF3C7", ml="#EDE9FE", fm="#CCFBF1", ev="#E2E8F0", out="#1E3A5F")
S = dict(src="#5B8DB8", prep="#64748B", base="#B45309", ml="#6D28D9", fm="#0F766E", ev="#475569", out="#1E3A5F")
INK, MUTED, NAVY, LINE = "#0F172A", "#475569", "#1E3A5F", "#1E293B"

# type scale (pt). Nothing is smaller than F_S.
F_HEAD, F_TITLE, F_MODEL, F_BODY, F_S = 10.2, 9.4, 8.8, 8.4, 8.2

W, H = 11.0, 9.0
fig = plt.figure(figsize=(W, H), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def rbox(x, y, w, h, fc, ec, lw=0.9, r=0.05, ls="-", z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def T(x, y, s, size=F_BODY, weight="normal", color=INK, ha="center", va="center", style="normal", z=6, ls=1.12):
    return ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va, style=style,
                   zorder=z, linespacing=ls)


def wrap(s, n):
    return "\n".join(textwrap.wrap(s, n))


def badge(x, y, n, fc=NAVY):
    ax.add_patch(Circle((x, y), 0.095, fc=fc, ec="white", lw=0.8, zorder=9))
    T(x, y - 0.002, str(n), size=F_S, weight="bold", color="white", z=10)


def poly(pts, dashed=False, head=True, lw=1.25, color=LINE):
    ls = (0, (3.2, 2.2)) if dashed else "-"
    xs, ys = zip(*pts)
    if head:
        if len(pts) > 2:
            ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=4)
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=8.5, color=color,
                                     lw=lw, ls=ls, shrinkA=0, shrinkB=0, zorder=4))
    else:
        ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=4)


def logo(name, x, y, w, h):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec="none", zorder=5))
    ax.imshow(mpimg.imread(LOGOS / name), extent=(x, x + w, y, y + h), aspect="auto", zorder=6, interpolation="antialiased")


C1, C2, C3, C4, C5 = (0.15, 1.75), (2.00, 3.45), (3.70, 6.70), (6.95, 9.05), (9.35, 10.85)
cols = {1: C1, 2: C2, 3: C3, 4: C4, 5: C5}
TOP = 7.96                      # top of panel A content
SPI_Y, ONI_Y, AGR_Y = 7.075, 5.255, 3.425   # lane centres

heads = {1: ("01  Data\nAcquisition", "What is collected"),
         2: ("02  Data\nPreparation", "How data become indicators"),
         3: ("03  Forecasting\nFramework", "How drought is predicted"),
         4: ("04  Evaluation and\nProspective Forecasting", "How forecasts are tested and used"),
         5: ("05  Research and\nAgricultural Insights", "What the study delivers")}
T(0.07, 8.82, "A", size=13, weight="bold", color=NAVY, ha="left")
for k, (x0, x1) in cols.items():
    cx = (x0 + x1) / 2
    T(cx, 8.58, heads[k][0], size=F_HEAD, weight="bold")
    T(cx, 8.27, heads[k][1], size=F_S, color=MUTED)
    ax.plot([x0, x1], [8.13, 8.13], color=NAVY, lw=1.4, zorder=3)

def source_box(y, h, title, sub, tag, lg, lg_size, accent=S["src"]):
    rbox(C1[0], y, 1.6, h, C["src"], S["src"])
    ly = y + h - lg_size[1] - 0.1
    logo(lg, 0.23, ly, lg_size[0], lg_size[1])
    T(1.68, ly + lg_size[1] / 2, tag, size=F_S, color=accent, style="italic", ha="right")
    T(0.25, y + 0.42, title, size=F_TITLE, weight="bold", ha="left")
    T(0.25, y + 0.2, sub, size=F_S, color=MUTED, ha="left")

source_box(6.5, 1.15, "ERA5 rainfall", "Daily · 1940–2026", "Primary\ntarget", "c3s.png", (0.72, 0.374))
source_box(4.7, 1.1, "Oceanic Niño Index", "NOAA CPC · monthly", "Optional\ncovariate", "noaa.png", (0.44, 0.44))
source_box(2.925, 1.0, "Rice production", "PSA · by province", "Exposure,\nassociation", "psa.png", (0.40, 0.40))

def prep_box(y, h, title, lines, badge_n=None, tag=None):
    rbox(C2[0], y, 1.45, h, C["prep"], S["prep"])
    nt = title.count("\n") + 1
    T(C2[0] + 0.1, y + h - 0.1, title, size=F_TITLE, weight="bold", ha="left", va="top")
    y0 = y + h - 0.1 - 0.165 * nt - 0.08
    for i, ln in enumerate(lines):
        T(C2[0] + 0.1, y0 - 0.15 * i, ln, size=F_S, color=MUTED, ha="left", va="top")
    if tag:
        T(C2[0] + 0.1, y + 0.13, tag, size=F_S, color=NAVY, ha="left", style="italic")
    if badge_n:
        badge(C2[1] - 0.03, y + h - 0.02, badge_n)

prep_box(6.5, 1.15, "SPI-3\ndrought index", ["17 regions", "drought: ≤ −1"], 1, "see panel B")
prep_box(4.7, 1.1, "ONI as\nlagged input", ["known to t−1", "not part of SPI-3"], 2)
prep_box(2.925, 1.0, "Rainfed\nrice share", ["of palay output", "mean 2021–25"])
poly([(C1[1], SPI_Y), (C2[0], SPI_Y)])
poly([(C1[1], ONI_Y), (C2[0], ONI_Y)], dashed=True)
poly([(C1[1], AGR_Y), (C2[0], AGR_Y)])

FX0, FW = C3[0], C3[1] - C3[0]
rbox(FX0, 4.1, FW, TOP - 4.1, "#FBFCFE", "#94A3B8", lw=1.0, r=0.07)
rbox(FX0 + 0.1, 7.6, 1.38, 0.28, "white", S["prep"], lw=0.8, r=0.04)
T(FX0 + 0.79, 7.74, "Run 1 · SPI-3 only", size=F_S, weight="bold")
rbox(FX0 + 1.54, 7.6, 1.36, 0.28, "white", S["prep"], lw=0.8, r=0.04)
T(FX0 + 2.22, 7.74, "Run 2 · SPI-3 + ONI", size=F_S, weight="bold")

BX, BW, BH = FX0 + 0.12, FW - 0.24, 0.85

def block(y, fc, ec, title, models, plain, tag, extra, badge_n=None):
    rbox(BX, y, BW, BH, fc, ec, lw=1.0)
    T(BX + 0.09, y + 0.72, title, size=F_TITLE, weight="bold", ha="left")
    T(BX + BW - 0.08, y + 0.72, tag, size=F_S, weight="bold", color=ec, ha="right")
    T(BX + 0.09, y + 0.53, models, size=F_MODEL, weight="bold", ha="left")
    T(BX + 0.09, y + 0.34, plain, size=F_S, color=MUTED, ha="left")
    T(BX + 0.09, y + 0.15, extra, size=F_S, ha="left", style="italic")
    if badge_n:
        badge(BX + BW - 0.02, y + BH - 0.02, badge_n)

block(6.65, C["base"], S["base"], "Statistical baselines", "Climatology · Persistence",
      "Rules from history and recent values", "RULE-BASED", "no ONI run")
block(5.74, C["ml"], S["ml"], "Machine learning", "LightGBM · Random forest",
      "Learn patterns from historical data", "TRAINED", "Run 2: ONI at lags 1 to 3", 3)
block(4.83, C["fm"], S["fm"], "Foundation models", "Chronos-2 · TimesFM 2.5 · Timestral",
      "Pretrained; applied without retraining", "ZERO-SHOT", "Run 2: ONI covariate (TimesFM: held)")

# output strip: median, quantile range and drought probability (schematic, no results)
ax.plot([FX0 + 0.12, C3[1] - 0.12], [4.78, 4.78], color="#CBD5E1", lw=0.8, zorder=3)
yt = 4.5
ax.plot([3.85, 5.15], [yt, yt], color=NAVY, lw=1.0, ls=(0, (3, 2)), zorder=4)
T(5.18, yt, "−1", size=F_S, color=NAVY, ha="left")
for xx, lo, hi, med, lab in [(4.2, 4.46, 4.7, 4.58, "+1"), (4.55, 4.4, 4.72, 4.57, "+2"), (4.9, 4.33, 4.74, 4.55, "+3")]:
    ax.add_patch(Rectangle((xx - 0.055, lo), 0.11, hi - lo, fc="#CBD5E1", ec=MUTED, lw=0.6, zorder=4))
    if lo < yt:
        ax.add_patch(Rectangle((xx - 0.055, lo), 0.11, yt - lo, fc=NAVY, ec="none", alpha=0.75, zorder=5))
    ax.add_patch(Circle((xx, med), 0.024, fc=INK, ec="none", zorder=6))
    T(xx, 4.24, lab, size=F_S, color=MUTED)
T(5.45, 4.46, "dot: median\nbar: 0.1–0.9 quantiles\nshaded: P(drought)\nx: months ahead", size=F_S, ha="left", ls=1.15)

# arrows into the framework
poly([(C2[1], SPI_Y), (C3[0], SPI_Y)])
poly([(C2[1], ONI_Y), (C3[0], ONI_Y)], dashed=True)

EX, EW = C4[0], C4[1] - C4[0]
# Historical backtesting
rbox(EX, 5.8, EW, 2.16, C["ev"], S["ev"])
T(EX + 0.1, 7.83, "Historical backtesting", size=F_TITLE, weight="bold", ha="left")
T(EX + 0.1, 7.65, "Origin-constrained evaluation", size=F_S, color=MUTED, ha="left", style="italic")
T(EX + 0.1, 7.46, "1997–98, 2015–16 Super El Niño", size=F_S, ha="left")
T(EX + 0.1, 7.3, "2012–13 neutral period", size=F_S, ha="left")
badge(EX + EW - 0.03, 7.93, 4)
ty = 6.9
ax.add_patch(Rectangle((EX + 0.1, ty), 0.55, 0.24, fc="#CBD5E1", ec=MUTED, lw=0.6, zorder=4))
T(EX + 0.375, ty + 0.12, "past", size=F_S)
ox = EX + 0.68
ax.plot([ox, ox], [ty - 0.05, ty + 0.3], color=NAVY, lw=1.3, zorder=5)
for i, lab in enumerate(["+1", "+2", "+3"]):
    ax.add_patch(Rectangle((ox + 0.03 + 0.235 * i, ty), 0.23, 0.24, fc=MUTED, ec="white", lw=0.5, zorder=4))
    T(ox + 0.03 + 0.235 * i + 0.115, ty + 0.12, lab, size=F_S, weight="bold", color="white")
ax.add_patch(Rectangle((ox + 0.76, ty), 0.52, 0.24, fc="white", ec=MUTED, lw=0.8, ls=(0, (2, 1.5)), zorder=4))
T(ox + 1.02, ty + 0.12, "actual", size=F_S)
T(EX + 0.1, 6.76, "origin t: inputs end at t", size=F_S, color=MUTED, ha="left")
T(EX + 0.1, 6.57, "Metrics", size=F_BODY, weight="bold", color=NAVY, ha="left")
for i, (g, r) in enumerate([("Accuracy", "MAE, CRPS"), ("Skill", "vs climatology"),
                            ("Detection", "hit, false alarm"), ("Calibration", "Brier, coverage")]):
    T(EX + 0.1, 6.4 - 0.15 * i, g, size=F_S, weight="bold", ha="left")
    T(EX + 0.97, 6.4 - 0.15 * i, r, size=F_S, ha="left")

# Prospective forecast
rbox(EX, 4.1, EW, 1.52, C["ev"], S["ev"])
T(EX + 0.1, 5.46, "Prospective forecast", size=F_TITLE, weight="bold", ha="left")
steps = [("Origin", "Oct 2026", 0, 0), ("Predict", "Nov–Jan", 1, 0), ("Freeze", "+ hash", 0, 1), ("Score", "later", 1, 1)]
for a_, b_, cx_, cy_ in steps:
    x0 = EX + 0.06 + cx_ * 1.0
    y0_ = 4.9 - cy_ * 0.4
    ax.add_patch(Polygon([[x0, y0_], [x0 + 0.86, y0_], [x0 + 0.94, y0_ + 0.18], [x0 + 0.86, y0_ + 0.36], [x0, y0_ + 0.36], [x0 + 0.08, y0_ + 0.18]],
                         fc="white", ec=MUTED, lw=0.7, zorder=4))
    T(x0 + 0.47, y0_ + 0.255, a_, size=F_S, weight="bold")
    T(x0 + 0.47, y0_ + 0.1, b_, size=F_S, color=MUTED)
badge(EX + 0.06 + 0.86, 4.5 + 0.36, 5)
T(EX + 0.1, 4.4, "ML refitted to Oct 2026;", size=F_S, ha="left")
T(EX + 0.1, 4.24, "foundation models not retrained", size=F_S, ha="left")

# Agricultural exposure
rbox(EX, 3.0, EW, 0.85, C["prep"], S["prep"])
T(EX + 0.1, 3.7, "Agricultural exposure", size=F_TITLE, weight="bold", ha="left")
T(EX + 0.1, 3.51, "P(drought) × rainfed share", size=F_MODEL, weight="bold", color=NAVY, ha="left")
T(EX + 0.1, 3.33, "16 regions ranked", size=F_S, color=MUTED, ha="left")
T(EX + 0.1, 3.16, "association, not crop loss", size=F_S, color=MUTED, ha="left", style="italic")

# arrows 03 -> 04
bus = 6.825
poly([(C3[1], 6.03), (bus, 6.03)], head=False)
poly([(bus, 6.03), (bus, 6.88), (EX, 6.88)])
poly([(bus, 6.03), (bus, 4.86), (EX, 4.86)])
poly([(EX + EW / 2, 4.1), (EX + EW / 2, 3.85)])
T(EX + EW / 2 + 0.08, 3.975, "P(drought)", size=F_S, color=MUTED, ha="left")
poly([(C2[1], AGR_Y), (EX, AGR_Y)])
T(5.2, AGR_Y + 0.14, "rainfed share of palay production", size=F_S, color=MUTED)

OX, OW = C5[0], C5[1] - C5[0]

def out_box(y, h, title, bullets, foot=None):
    rbox(OX, y, OW, h, C["out"], S["out"])
    T(OX + 0.1, y + h - 0.1, title, size=F_TITLE, weight="bold", color="white", ha="left", va="top")
    yy = y + h - 0.62
    for b in bullets:
        t = wrap(b, 19)
        n = t.count("\n") + 1
        T(OX + 0.1, yy, "•", size=F_S, color="white", ha="left", va="top")
        T(OX + 0.22, yy, t, size=F_S, color="white", ha="left", va="top")
        yy -= 0.145 * n + 0.07
    if foot:
        T(OX + 0.1, y + 0.1, wrap(foot, 22), size=F_S, color="#CBD5E1", ha="left", va="bottom", style="italic")

out_box(5.75, 2.21, "Scientific\ncontributions",
        ["Skill at 1 to 3 months", "Drought detection", "Does ONI help?", "Foundation vs ML models", "Rainfed vs irrigated"])
out_box(3.0, 2.5, "Practical\ncontributions",
        ["Regional drought forecasts", "Exposure ranking", "Early-warning research input", "Evidence for operational studies"],
        "Research output, not an official warning")
poly([(EX + EW, 6.88), (OX, 6.88)])
poly([(EX + EW, 4.86), (OX, 4.86)])
poly([(EX + EW, AGR_Y), (OX, AGR_Y)])

poly([(3.9, 3.05), (4.25, 3.05)])
T(4.33, 3.05, "primary data flow", size=F_S, color=MUTED, ha="left")
poly([(3.9, 2.9), (4.25, 2.9)], dashed=True)
T(4.33, 2.9, "optional covariate (ONI)", size=F_S, color=MUTED, ha="left")

rbox(0.15, 1.97, 10.7, 0.8, "#F8FAFC", "#94A3B8", lw=0.9, r=0.05)
T(0.25, 2.5, "Temporal\nsafeguards", size=F_TITLE, weight="bold", color=NAVY, ha="left")
chips = ["SPI reference ends before the window", "Inputs end at origin t; ONI up to t−1",
         "Models fitted before window; settings fixed", "Self-tests: post-origin data altered",
         "Live forecast frozen; SHA-256 manifest"]
cw = 1.83
for i, s in enumerate(chips):
    x0 = 1.4 + i * (cw + 0.06)
    rbox(x0, 2.2, cw, 0.5, "white", "#CBD5E1", lw=0.7, r=0.04)
    badge(x0 + 0.14, 2.45, i + 1)
    T(x0 + 0.28, 2.45, wrap(s, 24), size=F_S, ha="left")
T(1.4, 2.06, "Not addressed:", size=F_S, weight="bold", color="#92400E", ha="left")
T(2.42, 2.06, "data revisions and publication lag  ·  foundation-model pretraining overlap  ·  few independent events",
  size=F_S, color="#92400E", ha="left")

ax.plot([0.15, 10.85], [1.9, 1.9], color="#CBD5E1", lw=0.8, zorder=2)
T(0.07, 1.74, "B", size=13, weight="bold", color=NAVY, ha="left")
T(0.37, 1.74, "SPI-3 construction", size=F_HEAD, weight="bold", ha="left")
T(2.35, 1.74, "(expands step 02)", size=F_S, color=MUTED, ha="left")


def icon_rain(cx, cy):
    for dx, r in [(-0.07, 0.05), (0, 0.065), (0.075, 0.048)]:
        ax.add_patch(Circle((cx + dx, cy + 0.04), r, fc="none", ec=INK, lw=0.9, zorder=7))
    ax.add_patch(Rectangle((cx - 0.15, cy - 0.02), 0.3, 0.07, fc="white", ec="none", zorder=8))
    ax.plot([cx - 0.15, cx + 0.15], [cy - 0.02, cy - 0.02], color=INK, lw=0.9, zorder=9)
    for dx in (-0.08, 0.0, 0.08):
        ax.plot([cx + dx, cx + dx - 0.03], [cy - 0.06, cy - 0.12], color=INK, lw=0.9, zorder=9)

def icon_cal(cx, cy):
    ax.add_patch(Rectangle((cx - 0.12, cy - 0.11), 0.24, 0.22, fc="none", ec=INK, lw=0.9, zorder=7))
    ax.plot([cx - 0.12, cx + 0.12], [cy + 0.05, cy + 0.05], color=INK, lw=0.9, zorder=7)
    for i, h in enumerate([0.05, 0.09, 0.06]):
        ax.add_patch(Rectangle((cx - 0.085 + i * 0.065, cy - 0.09), 0.04, h, fc=INK, ec="none", zorder=7))

def icon_mean(cx, cy):
    for dx, dy in [(-0.12, 0.07), (-0.12, -0.0), (-0.12, -0.08)]:
        ax.add_patch(Circle((cx + dx, cy + dy), 0.02, fc=INK, ec="none", zorder=7))
        ax.plot([cx + dx, cx + 0.07], [cy + dy, cy - 0.005], color=INK, lw=0.7, zorder=7)
    ax.add_patch(Circle((cx + 0.09, cy - 0.005), 0.04, fc="none", ec=INK, lw=1.0, zorder=7))

def icon_roll(cx, cy):
    for i in range(5):
        ax.add_patch(Rectangle((cx - 0.15 + i * 0.06, cy - 0.04), 0.055, 0.1, fc=("#CBD5E1" if 1 <= i <= 3 else "white"), ec=INK, lw=0.7, zorder=7))
    ax.plot([cx - 0.09, cx - 0.09, cx + 0.09, cx + 0.09], [cy - 0.07, cy - 0.1, cy - 0.1, cy - 0.07], color=INK, lw=0.9, zorder=7)

def icon_gamma(cx, cy):
    x = np.linspace(0, 1, 60); y = (x ** 1.6) * np.exp(-4.2 * x); y = y / y.max()
    ax.plot(cx - 0.14 + 0.28 * x, cy - 0.09 + 0.2 * y, color=INK, lw=1.0, zorder=7)
    ax.plot([cx - 0.14, cx + 0.14], [cy - 0.09, cy - 0.09], color=INK, lw=0.7, zorder=7)

def icon_bell(cx, cy):
    x = np.linspace(-2.6, 2.6, 80); y = np.exp(-x ** 2 / 2)
    ax.plot(cx + x * 0.055, cy - 0.09 + 0.2 * y, color=INK, lw=1.0, zorder=7)
    ax.plot([cx - 0.14, cx + 0.14], [cy - 0.09, cy - 0.09], color=INK, lw=0.7, zorder=7)

def icon_spi(cx, cy):
    ax.plot([cx - 0.14, cx + 0.14], [cy - 0.02, cy - 0.02], color=INK, lw=0.9, zorder=7)
    for t in (-0.09, 0.0, 0.09):
        ax.plot([cx + t, cx + t], [cy - 0.05, cy + 0.01], color=INK, lw=0.8, zorder=7)
    ax.add_patch(Circle((cx - 0.09, cy + 0.07), 0.03, fc=NAVY, ec="none", zorder=7))

chain = [("Daily rainfall", ["ERA5", "43 points"], icon_rain),
         ("Monthly total", ["kept if ≥ 90%", "of days present"], icon_cal),
         ("Regional mean", ["17 regions,", "1–3 points each"], icon_mean),
         ("3-month sum", ["rolling sum", "ending at t"], icon_roll),
         ("Gamma fit", ["per month of year", "30-year reference"], icon_gamma),
         ("Normal score", ["standard normal", "transform"], icon_bell),
         ("SPI-3", ["drought if", "SPI-3 ≤ −1"], icon_spi)]
bw, gap, y0, bh = 1.1, 0.12, 0.55, 1.07
for i, (ttl, sub, ic) in enumerate(chain):
    x0 = 0.15 + i * (bw + gap)
    last = i == len(chain) - 1
    rbox(x0, y0, bw, bh, C["prep"], NAVY if last else S["prep"], lw=1.8 if last else 0.9)
    ic(x0 + bw / 2, y0 + bh - 0.22)
    T(x0 + bw / 2, y0 + 0.54, ttl, size=F_BODY, weight="bold")
    for j, ln in enumerate(sub):
        T(x0 + bw / 2, y0 + 0.37 - 0.15 * j, ln, size=F_S, color=MUTED)
    if i < len(chain) - 1:
        poly([(x0 + bw, y0 + bh / 2), (x0 + bw + gap, y0 + bh / 2)], lw=1.1)
badge(0.15 + 4 * (bw + gap) + bw - 0.02, y0 + bh - 0.02, 1)
T(0.15, 0.33, "ONI is attached to the regional table separately and never enters SPI-3.",
  size=F_BODY, color=MUTED, ha="left", style="italic")

# drought threshold illustration
xs = np.linspace(-3, 3, 200)
px = lambda s: 8.95 + (s + 3) / 6 * 1.85
py = lambda v: 0.78 + v * 0.7
pdf = np.exp(-xs ** 2 / 2)
ax.plot(px(xs), py(pdf), color=INK, lw=1.1, zorder=5)
m = xs <= -1
ax.fill_between(px(xs[m]), 0.78, py(pdf[m]), color=NAVY, alpha=0.85, lw=0, zorder=4)
ax.plot([px(-3), px(3)], [0.78, 0.78], color=INK, lw=0.9, zorder=5)
ax.plot([px(-1), px(-1)], [0.78, py(np.exp(-0.5)) + 0.1], color=NAVY, lw=1.0, ls=(0, (3, 2)), zorder=5)
for s in (-2, 0, 2):
    ax.plot([px(s), px(s)], [0.78, 0.74], color=INK, lw=0.8, zorder=5)
    T(px(s), 0.62, f"{s:+d}".replace("-", "−") if s else "0", size=F_S, color=MUTED)
T(px(-1), 0.62, "−1", size=F_S, weight="bold", color=NAVY)
T(px(-2.55), 0.36, "drier", size=F_S, color=MUTED)
T(px(2.55), 0.36, "wetter", size=F_S, color=MUTED)
T(px(0), 0.36, "SPI-3", size=F_S, weight="bold")
T(px(-1) - 0.06, py(np.exp(-0.5)) + 0.2, "drought:\nSPI-3 ≤ −1", size=F_S, weight="bold", color=NAVY, ha="right")
T(px(0.75), py(0.97), "near 0:\nnormal", size=F_S, color=MUTED, ha="left")

ax.set_xlim(0, W); ax.set_ylim(0, H)
fig.savefig(OUT / "methodology_hybrid.svg")
fig.savefig(OUT / "methodology_hybrid.pdf")
fig.savefig(OUT / "methodology_hybrid.png", dpi=300)
print("wrote", OUT)

# grayscale print preview (QA only; not a deliverable)
from PIL import Image
Image.open(OUT / "methodology_hybrid.png").convert("L").resize((1650, 1350)).save(D / "source" / "preview_grayscale.png")
