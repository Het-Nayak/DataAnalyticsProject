"""Region summary tests: growth formula and sample flags (synthetic numbers only)."""

import math

import pandas as pd

from euconv.summary import build_summary, log_growth


def test_log_growth_formula():
    # GDP index doubles, population unchanged, over 10 years -> ln(2)/10*100 % per year
    assert math.isclose(log_growth(100, 200, 50, 50, 10), math.log(2) * 10)
    # population doubles too -> zero per-head growth
    assert math.isclose(log_growth(100, 200, 50, 100, 10), 0.0, abs_tol=1e-12)
    assert math.isnan(log_growth(100, None, 50, 50, 10))       # missing input -> empty, never estimated


def test_flags_and_growth(monkeypatch):
    rows = []
    for g in ("AT11", "RO11"):
        for y in range(2000, 2005):
            missing = g == "RO11" and y in (2001, 2002)          # gap like Romania's
            rows.append({"geo": g, "geo_label": g, "country": g[:2], "year": y,
                         "gdp_pps_per_head": None if missing else 100.0 + y - 2000,
                         "gdp_pps_index_eu100": None if missing else (70.0 if g == "RO11" else 120.0),
                         "real_gdp_index_2020": 100.0 + (y - 2000) * 10, "population_thousand": 1000.0})
    wide = pd.DataFrame(rows)
    monkeypatch.setattr("euconv.summary.sector_shares", lambda snap, c, y: pd.DataFrame(index=pd.Index([], name="geo")))
    cfg = {"project": {"countries": ["AT", "RO"]},
           "summary": {"base_year": 2000, "alt_base_year": 2001, "end_year": 2004, "sigma_full_from": 2003, "sector_year": 2000}}
    out = build_summary(wide, None, cfg).set_index("geo")
    assert out.loc["AT11", "in_sigma_balanced_2000_2004"] == 1 and out.loc["RO11", "in_sigma_balanced_2000_2004"] == 0
    assert out.loc["RO11", "in_sigma_full_2003_2004"] == 1
    assert out.loc["RO11", "in_beta_base_2000"] == 1 and out.loc["RO11", "in_beta_base_2001"] == 0
    assert math.isclose(out.loc["AT11", "real_gdp_per_head_growth_2000_2004_pct_per_year"],
                        round(math.log(140 / 100) / 4 * 100, 4))
    assert out.loc["RO11", "income_group_2000"] == "below 75% of EU"
