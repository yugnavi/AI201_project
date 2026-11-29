"""Standardized Precipitation Index (SPI) with an explicit, leakage-free reference period.

    spi(precip, scale=3, ref_start="1951-01", ref_end="1980-12")

Method (McKee et al. 1993, standard gamma approach):
1. k-month rolling sum of monthly precipitation (window ends at month t).
2. For each calendar month separately, fit a gamma distribution (location fixed at 0)
   to the positive rolling sums inside the reference period; q = share of zeros.
3. H(x) = q + (1 - q) * GammaCDF(x);  SPI = Phi^-1(H), with H clipped to [1e-6, 1 - 1e-6].

Leakage rule: the reference period must END BEFORE the first forecast origin of a fold.
`reference_for(origin_start, years)` returns the 30 years before an event window.

Run `python src/spi.py` for a self-test on synthetic data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def reference_for(origin_start: str, years: int = 30) -> tuple[str, str]:
    """Reference window = the `years` full calendar years before the year of origin_start."""
    y = pd.Period(origin_start, "M").year
    return f"{y - years}-01", f"{y - 1}-12"


def spi(precip: pd.Series, scale: int = 3, ref_start: str = "1951-01", ref_end: str = "1980-12") -> pd.Series:
    """precip: monthly totals indexed by pandas Period('M') or 'YYYY-MM' strings, sorted, no gaps in index."""
    s = precip.copy()
    s.index = pd.PeriodIndex(s.index, freq="M")
    acc = s.rolling(scale, min_periods=scale).sum()
    ref = acc[(acc.index >= pd.Period(ref_start, "M")) & (acc.index <= pd.Period(ref_end, "M"))]
    out = pd.Series(np.nan, index=acc.index, name=f"spi{scale}")
    for m in range(1, 13):
        r = ref[ref.index.month == m].dropna()
        if len(r) < 20:
            raise ValueError(f"month {m}: only {len(r)} reference values; need >= 20")
        q = (r <= 0).mean()
        pos = r[r > 0]
        a, _, scl = stats.gamma.fit(pos, floc=0)
        x = acc[acc.index.month == m]
        h = q + (1 - q) * stats.gamma.cdf(x.clip(lower=0), a, loc=0, scale=scl)
        h = np.clip(h, 1e-6, 1 - 1e-6)
        out.loc[x.index] = np.where(x.isna(), np.nan, stats.norm.ppf(h))
    return out


def _self_test() -> None:
    rng = np.random.default_rng(0)
    idx = pd.period_range("1940-01", "2026-10", freq="M")
    season = 150 + 120 * np.sin(2 * np.pi * (idx.month - 4) / 12)
    precip = pd.Series(rng.gamma(4, season / 4), index=idx)
    precip[(idx >= pd.Period("2015-10", "M")) & (idx <= pd.Period("2016-04", "M"))] *= 0.35  # fake drought
    ref = reference_for("2015-07")
    s = spi(precip, 3, *ref)
    inref = s[(s.index >= pd.Period(ref[0], "M")) & (s.index <= pd.Period(ref[1], "M"))]
    print(f"reference {ref}: SPI mean {inref.mean():.2f}, sd {inref.std():.2f} (expect ~0, ~1)")
    print("drought window SPI-3:", s["2015-12":"2016-04"].round(2).tolist(), "(expect <= -1)")
    assert abs(inref.mean()) < 0.1 and abs(inref.std() - 1) < 0.1
    assert (s["2015-12":"2016-04"] < -1).all()
    print("self-test passed")


if __name__ == "__main__":
    _self_test()
