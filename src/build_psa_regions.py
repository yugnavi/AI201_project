"""PSA palay (irrigated / rainfed) provinces -> the 17 regions in config/regions.yaml.

Usage:
    python src/build_psa_regions.py

Input : data/raw/psa/palay_ecosystem.csv   (production, mt; wide: one column per "<year> Quarter <q>")
        data/raw/psa/palay_area.csv        (area harvested, ha; same layout; optional, python src/download_psa.py --area)
Output: data/processed/psa_region_quarterly.csv   region, year, quarter, irrigated_mt, rainfed_mt, rainfed_share,
                                                  irrigated_ha, rainfed_ha, irrigated_yield_tha, rainfed_yield_tha
        data/processed/psa_region_rainfed_share.csv  region, rainfed_share (mean of full years 2021-2025), n_years
        results/psa_check.txt                          consistency checks vs PSA's own region rows

Rules:
* Region = sum of the province / city rows listed under it in the table (hierarchy is given by the
  leading dots of the Geolocation label: 2 dots = region, 4 dots = province/city).
* Negros Island Region (NIR, 2024+): its children are mapped back to the pre-2024 regions so the
  series stays consistent (project convention): Negros Occidental (a/) + Bacolod City -> R06;
  Negros Oriental (b/) + Siquijor (b/) -> R07. The NIR parent row itself is ignored.
* ".." (not available) is NaN and is skipped in the sum (min_count=1), so a region-quarter is NaN only
  if every child is NaN. Partial reporting is listed in the check file; verify before trusting 2026.
* NCR has no palay rows in the table -> no exposure value (documented, not filled).
* Area (ha) is aggregated the same way. Yield (t/ha) = production / area, computed ONLY over children
  (provinces) where both production and area are reported for that quarter, then summed, so a province
  missing in one table never inflates or deflates the regional yield. Never an average of province yields.
  Yield is NaN where matched area is 0/NaN. The *_mt / *_ha columns keep the unmatched sums.
* Rainfed share = rainfed / (irrigated + rainfed) of PRODUCTION, association with water source only.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "psa" / "palay_ecosystem.csv"
SRC_AREA = ROOT / "data" / "raw" / "psa" / "palay_area.csv"
OUT_Q = ROOT / "data" / "processed" / "psa_region_quarterly.csv"
OUT_S = ROOT / "data" / "processed" / "psa_region_rainfed_share.csv"
CHECK = ROOT / "results" / "psa_check.txt"

REGION_CODE = {
    "CORDILLERA": "CAR", "REGION I ": "R01", "REGION II ": "R02", "REGION III ": "R03",
    "REGION IV-A ": "R4A", "MIMAROPA": "MIMAROPA", "REGION V ": "R05", "REGION VI ": "R06",
    "REGION VII ": "R07", "REGION VIII ": "R08", "REGION IX ": "R09", "REGION X ": "R10",
    "REGION XI ": "R11", "REGION XII ": "R12", "REGION XIII ": "R13", "BANGSAMORO": "BARMM",
}
# NIR children -> old region (matched on the label with footnote letters stripped)
NIR_REMAP = {"Negros Occidental": "R06", "Bacolod City": "R06", "Negros Oriental": "R07", "Siquijor": "R07"}


def code_for(label: str) -> str | None:
    up = label.upper().strip(". ") + " "
    for key, code in REGION_CODE.items():
        if up.startswith(key.upper()):
            return code
    return None


def clean(label: str) -> str:
    return re.sub(r"\s+[a-z]/$", "", label.strip(". ")).strip()


def hierarchy(path: Path) -> tuple[pd.DataFrame, list[str]]:
    """Read a PSA wide CSV and tag every row with its parent region (and region/child kind)."""
    df = pd.read_csv(path, na_values=[".."])
    df = df.rename(columns={"Ecosystem/Croptype": "eco"})
    qcols = [c for c in df.columns if "Quarter" in c]
    rows = []
    for eco, block in df.groupby("eco", sort=False):
        parent, in_nir = None, False
        for _, r in block.iterrows():
            lab = r["Geolocation"]
            dots = len(lab) - len(lab.lstrip("."))
            name = clean(lab)
            if dots == 0:
                parent, in_nir = None, False
                continue
            if dots == 2:
                if name.upper().startswith("NEGROS ISLAND"):
                    parent, in_nir = "NIR", True
                else:
                    parent, in_nir = code_for(lab), False
                rows.append({"eco": eco, "kind": "region", "region": parent, "name": name, **r[qcols].to_dict()})
            else:
                reg = NIR_REMAP.get(name) if in_nir else parent
                rows.append({"eco": eco, "kind": "child", "region": reg, "name": name, **r[qcols].to_dict()})
    return pd.DataFrame(rows), qcols


def to_long(agg: pd.DataFrame, qcols: list[str], value: str) -> pd.DataFrame:
    long = agg.reset_index().melt(id_vars=["eco", "region"], var_name="yq", value_name=value)
    long[["year", "quarter"]] = long["yq"].str.extract(r"(\d{4}) Quarter (\d)").astype(int)
    return long


def main() -> None:
    L, qcols = hierarchy(SRC)

    kids = L[(L.kind == "child") & L.region.notna()]
    agg = kids.groupby(["eco", "region"])[qcols].sum(min_count=1)

    long = to_long(agg, qcols, "mt")
    wide = long.pivot_table(index=["region", "year", "quarter"], columns="eco", values="mt", dropna=False).reset_index()
    wide = wide.rename(columns={"Irrigated Palay": "irrigated_mt", "Rainfed Palay": "rainfed_mt"})
    wide["rainfed_share"] = wide["rainfed_mt"] / (wide["rainfed_mt"] + wide["irrigated_mt"])

    area_lines: list[str] = []
    if SRC_AREA.exists():
        A, acols = hierarchy(SRC_AREA)
        assert acols == qcols, "area and production tables must have identical quarter columns"
        akids = A[(A.kind == "child") & A.region.notna()]
        aagg = akids.groupby(["eco", "region"])[qcols].sum(min_count=1)
        along = to_long(aagg, qcols, "ha")
        aw = along.pivot_table(index=["region", "year", "quarter"], columns="eco", values="ha", dropna=False).reset_index()
        aw = aw.rename(columns={"Irrigated Palay": "irrigated_ha", "Rainfed Palay": "rainfed_ha"})
        # matched yield: keep only (province, quarter) cells where production AND area are both reported
        key = ["eco", "region", "name"]
        P = kids.set_index(key)[qcols]
        Ak = akids.set_index(key)[qcols]
        common = P.index.intersection(Ak.index)
        Pm, Am = P.loc[common], Ak.loc[common]
        ok = Pm.notna() & Am.notna() & (Am > 0)
        mp = Pm.where(ok).groupby(level=["eco", "region"]).sum(min_count=1)
        ma = Am.where(ok).groupby(level=["eco", "region"]).sum(min_count=1)
        yl = to_long(mp, qcols, "p").merge(to_long(ma, qcols, "a")[["eco", "region", "year", "quarter", "a"]],
                                          on=["eco", "region", "year", "quarter"])
        yl["y"] = yl["p"] / yl["a"]
        yw = yl.pivot_table(index=["region", "year", "quarter"], columns="eco", values="y", dropna=False).reset_index()
        yw = yw.rename(columns={"Irrigated Palay": "irrigated_yield_tha", "Rainfed Palay": "rainfed_yield_tha"})
        wide = wide.merge(aw, on=["region", "year", "quarter"], how="left").merge(
            yw, on=["region", "year", "quarter"], how="left")
        # sanity checks on yield (t/ha): flag implausible values, do not clip
        area_lines = ["", "Yield sanity (t/ha, matched provinces); expected roughly 0.5-8 for palay:"]
        for c in ("irrigated_yield_tha", "rainfed_yield_tha"):
            v = wide[c].dropna()
            bad = wide[(wide[c] < 0.5) | (wide[c] > 8)]
            area_lines.append(f"{c}: n={len(v)} min={v.min():.2f} median={v.median():.2f} max={v.max():.2f} "
                              f"outside[0.5,8]={len(bad)}")
            if len(bad):
                area_lines.append("  e.g. " + "; ".join(f"{r.region} {int(r.year)}Q{int(r.quarter)}={getattr(r, c):.2f}"
                                                        for r in bad.head(8).itertuples()))
        pos0 = int(((Pm > 0) & (Am.fillna(0) == 0)).sum().sum())
        area_lines.append(f"province-quarters with production > 0 but area 0/NaN (excluded from yield): {pos0}")
    else:
        area_lines = ["", f"{SRC_AREA.name} not found: area/yield columns skipped (run download_psa.py --area)."]
    OUT_Q.parent.mkdir(parents=True, exist_ok=True)
    wide.to_csv(OUT_Q, index=False)

    # headline share: mean of the last 5 full years (2021-2025); 2026 is partial/preliminary
    ann = wide[wide.year.between(2021, 2025)].groupby(["region", "year"])[["irrigated_mt", "rainfed_mt"]].sum()
    share = (ann["rainfed_mt"] / (ann["rainfed_mt"] + ann["irrigated_mt"])).groupby("region").agg(["mean", "count"])
    share.columns = ["rainfed_share", "n_years"]
    share.round(4).to_csv(OUT_S)

    # ---- consistency checks vs PSA's own region rows (pre-NIR years, 2005-2022 annual totals)
    lines = ["PSA region aggregation check (sum of provinces vs PSA region row), annual totals",
             "rel. diff = (sum_of_children - region_row) / region_row; NIR remap applies to R06/R07 only from 2024", ""]
    regrow = L[L.kind == "region"].set_index(["eco", "region"])[qcols]
    for code in sorted(agg.index.get_level_values("region").unique()):
        for eco in ["Irrigated Palay", "Rainfed Palay"]:
            if (eco, code) not in regrow.index or (eco, code) not in agg.index:
                continue
            a, b = agg.loc[(eco, code)], regrow.loc[(eco, code)]
            diffs = []
            for y in (2005, 2010, 2015, 2020):
                cols = [c for c in qcols if c.startswith(str(y))]
                s, t = a[cols].sum(), b[cols].sum()
                diffs.append(f"{y}:{(s - t) / t:+.1%}" if t else f"{y}:n/a")
            lines.append(f"{code:9s} {eco:16s} " + "  ".join(diffs))
    nan_q = wide[wide.irrigated_mt.isna() | wide.rainfed_mt.isna()].groupby("region").size()
    lines += ["", "region-quarters with a missing ecosystem value (NaN):", nan_q.to_string() if len(nan_q) else "none",
              "", "Regions in output: " + ", ".join(sorted(wide.region.unique())),
              "NCR: no palay rows in the PSA table -> no rainfed share (exposure N/A)."]
    lines += area_lines
    CHECK.write_text("\n".join(lines))
    print("\n".join(lines))
    print("\nRainfed share (mean 2021-2025):")
    print(share.round(3).sort_values("rainfed_share", ascending=False).to_string())


if __name__ == "__main__":
    main()
