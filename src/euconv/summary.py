"""Stage: region summary, one row per region, built from the core panel and the sector table.

Purpose:  hand the methods owner the exact inputs for the convergence tests, computed once and documented,
          so every team member uses the same numbers and the same region sets.
Inputs:   2_cleaned_data/core_panel_wide.csv; raw nama_10r_3empers; [summary] in config
Outputs:  2_cleaned_data/region_summary.csv
Columns:
  start and end levels of GDP per head (PPS, and % of EU average), population
  real GDP per head growth, average per year, from the real GDP index and population:
      growth = ( ln(I_end / I_start) - ln(Pop_end / Pop_start) ) / years * 100
      (a log growth rate in % per year; uses only the start and end years)
  sector job shares in the sector year (agriculture, industry, construction, services)
  income group in the base year, using the EU cohesion thresholds (below 75%, 75-100%, above 100% of EU)
  sample flags: which regions have complete data for each test
Rules:    a value is computed only when every input exists; otherwise it stays empty (never estimated).
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from .coverage import restrict_to_nuts2
from .schema import parse_values, read_raw_csv

SECTORS = {"agriculture": ["A"], "industry": ["B-E"], "construction": ["F"],
           "services": ["G-I", "J", "K-N", "O-U"]}


def _at(wide: pd.DataFrame, col: str, year: int) -> pd.Series:
    return wide[wide["year"] == year].set_index("geo")[col]


def log_growth(i0, i1, p0, p1, years: int) -> float:
    if any(pd.isna(v) for v in (i0, i1, p0, p1)) or min(i0, i1, p0, p1) <= 0:
        return float("nan")
    return (math.log(i1 / i0) - math.log(p1 / p0)) / years * 100


def sector_shares(snap: Path, countries: set[str], year: int) -> pd.DataFrame:
    df = read_raw_csv(snap / "nama_10r_3empers" / "data.csv.gz")
    df, _ = restrict_to_nuts2(df, countries)
    df = df[(df["wstatus"] == "EMP") & (df["unit"] == "THS") & (df["TIME_PERIOD"] == str(year))].copy()
    df["v"] = parse_values(df["OBS_VALUE"])[0]
    piv = df.pivot(index="geo", columns="nace_r2", values="v")
    out = pd.DataFrame(index=piv.index)
    parts = sum((v for v in SECTORS.values()), [])
    total = piv[parts].sum(axis=1, min_count=len(parts))   # empty if any part is missing
    for name, codes in SECTORS.items():
        out[f"share_{name}_{year}_pct"] = (piv[codes].sum(axis=1, min_count=len(codes)) / total * 100).round(2)
    return out


def build_summary(wide: pd.DataFrame, snap: Path, cfg: dict) -> pd.DataFrame:
    s = cfg["summary"]
    b, b2, e, f, sy = (int(s[k]) for k in ("base_year", "alt_base_year", "end_year", "sigma_full_from", "sector_year"))
    countries = set(cfg["project"]["countries"])
    wide = wide.copy()
    wide["year"] = wide["year"].astype(int)
    regions = wide.drop_duplicates("geo").set_index("geo")[["geo_label", "country"]]
    out = regions.copy()

    for y in (b, b2, e):
        out[f"gdp_pps_per_head_{y}"] = _at(wide, "gdp_pps_per_head", y)
    for y in (b, e):
        out[f"gdp_pps_index_eu100_{y}"] = _at(wide, "gdp_pps_index_eu100", y)
        out[f"population_thousand_{y}"] = _at(wide, "population_thousand", y)
    out[f"population_thousand_{b2}"] = _at(wide, "population_thousand", b2)

    idx = {y: _at(wide, "real_gdp_index_2020", y) for y in (b, b2, e)}
    pop = {y: _at(wide, "population_thousand", y) for y in (b, b2, e)}
    for start in (b, b2):
        out[f"real_gdp_per_head_growth_{start}_{e}_pct_per_year"] = [
            round(log_growth(idx[start].get(g), idx[e].get(g), pop[start].get(g), pop[e].get(g), e - start), 4)
            for g in out.index]

    idx_b = out[f"gdp_pps_index_eu100_{b}"]
    out[f"income_group_{b}"] = pd.cut(idx_b, bins=[-1, 75, 100, 10_000], right=False,
                                      labels=["below 75% of EU", "75-100% of EU", "above 100% of EU"]).astype(object)
    out.loc[idx_b.isna(), f"income_group_{b}"] = ""

    out = out.join(sector_shares(snap, countries, sy))

    years_all = range(b, e + 1)
    pps = wide.pivot(index="geo", columns="year", values="gdp_pps_per_head")
    out[f"in_sigma_balanced_{b}_{e}"] = pps[list(years_all)].notna().all(axis=1).reindex(out.index).astype(int)
    out[f"in_sigma_full_{f}_{e}"] = pps[list(range(f, e + 1))].notna().all(axis=1).reindex(out.index).astype(int)
    for start in (b, b2):
        g = out[f"real_gdp_per_head_growth_{start}_{e}_pct_per_year"]
        out[f"in_beta_base_{start}"] = (out[f"gdp_pps_per_head_{start}"].notna() & g.notna()).astype(int)
    order = (["geo_label", "country"]
             + [f"gdp_pps_per_head_{y}" for y in (b, b2, e)]
             + [f"gdp_pps_index_eu100_{y}" for y in (b, e)]
             + [f"population_thousand_{y}" for y in (b, b2, e)]
             + [f"real_gdp_per_head_growth_{y}_{e}_pct_per_year" for y in (b, b2)]
             + [f"income_group_{b}"]
             + [c for c in out.columns if c.startswith("share_")]
             + [c for c in out.columns if c.startswith("in_")])
    return out[order].reset_index()


def run_summary(snap: Path, cfg: dict, processed_dir: Path) -> pd.DataFrame:
    wide = pd.read_csv(processed_dir / "core_panel_wide.csv", dtype={"geo": str})
    out = build_summary(wide, snap, cfg)
    out.to_csv(processed_dir / "region_summary.csv", index=False)
    return out
