"""
Project C: Are EU Regions Converging?
Data cleaning script: from the raw Eurostat downloads to the analysis-ready files.

Data Analytics module, Constructor University
Data preparation and reproducibility: Het Nayak

WHAT THIS SCRIPT DOES
    It reads the raw Eurostat files in 1_raw_data/<snapshot>/ and writes the four cleaned files
    that the team uses for the analysis:

        2_cleaned_data/core_panel_wide.csv    244 regions x 25 years (2000-2024), one column per indicator
        2_cleaned_data/core_panel_long.csv    the same values, one row per value, with Eurostat quality flags
        2_cleaned_data/core_indicators.csv    which Eurostat table and filter each indicator comes from
        2_cleaned_data/region_summary.csv     one row per region: inputs for the convergence tests

HOW TO RUN IT (from the main folder of the repository)
    pip install pandas
    python 5_code_data_cleaning/data_cleaning.py

    Optional:  --out <folder>   write the cleaned files to another folder (useful to compare with the
                                files in 2_cleaned_data/; the result is identical)

CLEANING STEPS (each one is a function below, run in this order by main())
    Step 1  Check the raw files are the original downloads (SHA-256 checksums from manifest.json)
    Step 2  Read the raw files safely (every column as text, nothing converted automatically)
    Step 3  Keep only EU-27 NUTS2 regions (drop countries, NUTS1, NUTS3, EU totals, non-EU regions,
            "extra-regio" and "not regionalised" codes)
    Step 4  Fix the list of regions: the 244 NUTS 2024 regions of the GDP table
    Step 5  Select one measure per indicator, check one value per region and year, keep 2000-2024,
            convert values to numbers (an empty value stays empty, never estimated or set to 0)
    Step 6  Build the long table (with region names and flag meanings) and the wide panel
    Step 7  Build the region summary: start and end levels, real growth per head, income group,
            sector job shares, and the flags that say which regions enter which test
    Step 8  Save the files
    Step 9  Quality checks (the script stops with an error if any check fails)

Requires Python 3.9 or newer and pandas. No other packages are needed.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd


# =====================================================================================================
# SETTINGS
# All choices made during data preparation are written here, in one place.
# The reasons for each choice are in docs/decision_log.md (decisions D1 to D10).
# =====================================================================================================

ROOT = Path(__file__).resolve().parent.parent          # main folder of the repository
SNAPSHOT = "20261022T122700Z"                          # raw download used by the project (22 Oct 2026)
RAW_DIR = ROOT / "1_raw_data" / SNAPSHOT
DEFAULT_OUT_DIR = ROOT / "2_cleaned_data"

# D1: fixed EU-27 panel. Eurostat writes Greece as EL (not GR).
EU27 = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU",
        "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}

# D4: the region list is taken from the GDP table, which uses the NUTS 2024 boundaries.
REGION_REFERENCE_TABLE = "nama_10r_2gdp"

# D5: years in the cleaned panel (the years with official regional GDP).
FIRST_YEAR, LAST_YEAR = 2000, 2024

# The 8 indicators. Each one = one Eurostat table + the filter that leaves exactly one measure.
# Column order in the output follows this list.
INDICATORS = [
    {"indicator": "gdp_pps_per_head", "label": "GDP per head, PPS (EU27 from 2020)",
     "dataset": "nama_10r_2gdp", "filters": {"freq": "A", "unit": "PPS_EU27_2020_HAB"}},
    {"indicator": "gdp_pps_index_eu100", "label": "GDP per head in PPS, % of EU27 average",
     "dataset": "nama_10r_2gdp", "filters": {"freq": "A", "unit": "PPS_HAB_EU27_2020"}},
    {"indicator": "gdp_eur_per_head", "label": "GDP per head, euro (current prices)",
     "dataset": "nama_10r_2gdp", "filters": {"freq": "A", "unit": "EUR_HAB"}},
    {"indicator": "real_gdp_growth_pct", "label": "Real GDP growth, % change on previous year",
     "dataset": "nama_10r_2gvagr", "filters": {"freq": "A", "na_item": "B1GQ", "unit": "PCH_PRE"}},
    {"indicator": "real_gdp_index_2020", "label": "Real GDP volume index, 2020 = 100",
     "dataset": "nama_10r_2gvagr", "filters": {"freq": "A", "na_item": "B1GQ", "unit": "I20"}},
    {"indicator": "population_thousand", "label": "Average population used for GDP per head, thousand persons",
     "dataset": "nama_10r_3popgdp", "filters": {"freq": "A", "unit": "THS"}},
    {"indicator": "employment_rate_20_64", "label": "Employment rate, age 20-64, % (LFS)",
     "dataset": "lfst_r_lfe2emprt", "filters": {"freq": "A", "unit": "PC", "sex": "T", "age": "Y20-64"}},
    # D7: youth unemployment for ages 15-29 (better coverage than 15-24: 5,240 vs 4,834 values)
    {"indicator": "youth_unemployment_15_29",
     "label": "Youth unemployment rate, age 15-29, % of labour force aged 15-29 (LFS)",
     "dataset": "yth_empl_110", "filters": {"freq": "A", "unit": "PC", "sex": "T", "age": "Y15-29"}},
]

# D2, D3, D8, D9: years used by the convergence tests
BASE_YEAR = 2000          # headline start year for the catch-up (beta) test
ALT_BASE_YEAR = 2003      # check run: start after the Belgian gap (2000-2002)
END_YEAR = 2024
SIGMA_FULL_FROM = 2012    # spread check with almost all regions (after the Romanian gap 2002-2011)
SECTOR_YEAR = 2000        # year of the sector job shares

# D10: sector groups from the NACE codes in the employment table
SECTOR_TABLE = "nama_10r_3empers"
SECTORS = {"agriculture": ["A"], "industry": ["B-E"], "construction": ["F"],
           "services": ["G-I", "J", "K-N", "O-U"]}

# Columns of Eurostat's SDMX-CSV files that are not dimensions
NON_DIMENSION_COLUMNS = {"DATAFLOW", "LAST UPDATE", "TIME_PERIOD", "OBS_VALUE", "OBS_FLAG", "CONF_STATUS"}


class CleaningError(Exception):
    """Raised when the data does not look as expected. The script stops instead of guessing."""


def log(message: str) -> None:
    print(message, flush=True)


# =====================================================================================================
# STEP 1: check the raw files are the original downloads
# =====================================================================================================

def verify_raw_files(raw_dir: Path, needed: list[str]) -> None:
    """Compare the SHA-256 checksum of every raw file with the one recorded at download time."""
    manifest = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))
    recorded = {d["code"]: d["files"][0]["sha256_received"] for d in manifest["datasets"]}
    for code in needed:
        path = raw_dir / code / "data.csv.gz"
        if not path.exists():
            raise CleaningError(f"Raw file missing: {path}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != recorded.get(code):
            raise CleaningError(f"{code}: checksum differs from manifest.json, the raw file was changed")
        log(f"  {code:<18} checksum OK")


# =====================================================================================================
# STEP 2: read the raw files safely
# =====================================================================================================

def read_raw(code: str) -> pd.DataFrame:
    """Read one Eurostat SDMX-CSV file.

    Every column is read as text and pandas' automatic missing-value detection is switched off.
    Without this, a code such as "NA" (a valid code in some Eurostat lists) would become empty,
    and codes such as "0101" could lose their leading zero.
    """
    with gzip.open(RAW_DIR / code / "data.csv.gz", "rt", encoding="utf-8-sig", newline="") as fh:
        df = pd.read_csv(fh, dtype=str, keep_default_na=False, na_values=[])
    for col in ("geo", "TIME_PERIOD", "OBS_VALUE"):
        if col not in df.columns:
            raise CleaningError(f"{code}: expected column '{col}' not found")
    return df


def to_number(raw: pd.Series) -> pd.Series:
    """Convert the text values to numbers. Empty text becomes missing (NaN), never 0.

    If a non-empty value cannot be read as a number, the script stops: such values must be looked at,
    not silently dropped. (In this snapshot there are none.)
    """
    text = raw.fillna("").astype(str).str.strip()
    numbers = pd.to_numeric(text.where(text != ""), errors="coerce")
    bad = (text != "") & numbers.isna()
    if bad.any():
        raise CleaningError(f"{int(bad.sum())} values are not numbers, e.g. {text[bad].head(3).tolist()}")
    return numbers


def load_labels() -> dict:
    """English names for the codes (regions, flags, ...) from Eurostat's code lists, stored with the snapshot."""
    return json.loads((RAW_DIR / "labels.json").read_text(encoding="utf-8"))["codelists"]


# =====================================================================================================
# STEP 3: keep only EU-27 NUTS2 regions
# =====================================================================================================

GEO_PATTERN = re.compile(r"^[A-Z]{2}[A-Z0-9]{0,3}$")


def geo_level(code: str) -> str:
    """Classify a geo code by its length: country = 2 characters, NUTS1 = 3, NUTS2 = 4, NUTS3 = 5.

    Codes that are not regions are named separately so they can be dropped on purpose:
      * aggregates such as EU27_2020 or EA20 (do not match the pattern)
      * regions outside the EU-27 (for example Norway, Switzerland, Turkey)
      * "extra-regio" codes ending in Z (for example DEZZ): activity with no territory, such as embassies
      * "not regionalised" codes ending in X (for example FRXX): values Eurostat could not assign to a region
    """
    if not isinstance(code, str) or not GEO_PATTERN.match(code):
        return "aggregate"
    if code[:2] not in EU27:
        return "outside_eu27"
    level = {2: "country", 3: "nuts1", 4: "nuts2", 5: "nuts3"}[len(code)]
    if len(code) > 2 and code[2:].strip("Z") == "":
        return level + "_extra_regio"
    if len(code) > 2 and code[2:].strip("X") == "":
        return level + "_not_regionalised"
    return level


def keep_eu27_nuts2(df: pd.DataFrame) -> pd.DataFrame:
    levels = {g: geo_level(g) for g in df["geo"].unique()}
    return df[df["geo"].map(levels) == "nuts2"].copy()


# =====================================================================================================
# STEP 4: fix the list of regions
# =====================================================================================================

def region_list(tables: dict[str, pd.DataFrame]) -> list[str]:
    """The 244 NUTS2 regions of the GDP table (NUTS 2024 boundaries).

    Other tables (the labour force survey) still contain some older region codes from before the
    boundary changes. Those cannot be matched one-to-one to the 2024 regions, so they are left out;
    they are listed in core_indicators.csv (column old_nuts_codes_left_out).
    """
    return sorted(keep_eu27_nuts2(tables[REGION_REFERENCE_TABLE])["geo"].unique())


# =====================================================================================================
# STEP 5: select one measure per indicator
# =====================================================================================================

def apply_filters(df: pd.DataFrame, filters: dict[str, str], name: str) -> pd.DataFrame:
    """Keep the rows of one measure, e.g. unit = PPS per inhabitant. Stops if a code does not exist,
    so a typing mistake can never produce an empty column without anyone noticing."""
    for column, value in filters.items():
        if column not in df.columns:
            raise CleaningError(f"{name}: column '{column}' not in the data")
        if not (df[column] == value).any():
            raise CleaningError(f"{name}: value '{value}' not found in column '{column}'")
        df = df[df[column] == value]
    return df


def check_one_value_per_region_year(df: pd.DataFrame, name: str) -> None:
    """After filtering there must be exactly one row per region and year.
    If not, a dimension (for example sex or age) was not filtered and values would be mixed up."""
    duplicated = df.duplicated(subset=["geo", "TIME_PERIOD"], keep=False)
    if duplicated.any():
        raise CleaningError(f"{name}: {int(duplicated.sum())} rows share a region and year; add a filter")


def extract_indicator(tables: dict[str, pd.DataFrame], spec: dict, regions: list[str]) -> tuple[pd.DataFrame, dict]:
    name = spec["indicator"]
    df = apply_filters(tables[spec["dataset"]], spec["filters"], name)
    df = keep_eu27_nuts2(df)
    check_one_value_per_region_year(df, name)

    old_codes = sorted(set(df["geo"]) - set(regions))            # older NUTS codes, not in the 2024 list
    df = df[df["geo"].isin(regions)]
    year = df["TIME_PERIOD"].astype(int)
    df = df[(year >= FIRST_YEAR) & (year <= LAST_YEAR)]

    part = pd.DataFrame({
        "geo": df["geo"].values,
        "year": df["TIME_PERIOD"].values,
        "indicator": name,
        "value": to_number(df["OBS_VALUE"]).values,
        "flag": df["OBS_FLAG"].values if "OBS_FLAG" in df.columns else "",
    })
    part = part[part["value"].notna()]                          # rows without a value are not kept

    info = {"indicator": name, "label": spec["label"], "dataset": spec["dataset"],
            "filters": "; ".join(f"{k}={v}" for k, v in spec["filters"].items()),
            "years": f"{part['year'].min()}-{part['year'].max()}",
            "n_values": len(part), "n_regions_with_any_value": part["geo"].nunique(),
            "old_nuts_codes_left_out": " ".join(old_codes)}
    return part, info


# =====================================================================================================
# STEP 6: long table and wide panel
# =====================================================================================================

def build_long(parts: list[pd.DataFrame], labels: dict) -> pd.DataFrame:
    long = pd.concat(parts, ignore_index=True)
    long.insert(1, "geo_label", long["geo"].map(labels["GEO"]).fillna(""))
    long.insert(2, "country", long["geo"].str[:2])
    long["flag"] = long["flag"].fillna("")
    # Eurostat flags: p = provisional, e = estimated, b = break in time series, u = low reliability, ...
    long["flag_label"] = long["flag"].map(labels["OBS_FLAG"]).fillna("")
    return long.sort_values(["indicator", "geo", "year"]).reset_index(drop=True)


def build_wide(long: pd.DataFrame, regions: list[str], labels: dict) -> pd.DataFrame:
    """One row for every region and year (244 x 25 = 6,100 rows), even when a value is missing,
    so gaps are visible as empty cells instead of missing rows."""
    order = [s["indicator"] for s in INDICATORS]
    wide = long.pivot(index=["geo", "year"], columns="indicator", values="value").reindex(columns=order)
    years = sorted(long["year"].unique())
    full_grid = pd.MultiIndex.from_product([regions, years], names=["geo", "year"])
    wide = wide.reindex(full_grid).reset_index()
    wide.insert(1, "geo_label", wide["geo"].map(labels["GEO"]).fillna(""))
    wide.insert(2, "country", wide["geo"].str[:2])
    return wide


# =====================================================================================================
# STEP 7: region summary (inputs for the convergence tests)
# =====================================================================================================

def value_in_year(wide: pd.DataFrame, column: str, year: int) -> pd.Series:
    return wide[wide["year"] == year].set_index("geo")[column]


def real_growth_per_head(i0, i1, p0, p1, years: int) -> float:
    """Average real growth of GDP per person, % per year (log growth rate).

        growth = ( ln(index_end / index_start) - ln(population_end / population_start) ) / years x 100

    The real GDP index removes price changes; subtracting population growth turns GDP growth into
    growth per person. Missing input -> missing result (never estimated).
    """
    if any(pd.isna(v) for v in (i0, i1, p0, p1)) or min(i0, i1, p0, p1) <= 0:
        return float("nan")
    return (math.log(i1 / i0) - math.log(p1 / p0)) / years * 100


def sector_shares(table: pd.DataFrame, year: int) -> pd.DataFrame:
    """Share of jobs in each sector in one year, % of all jobs (agriculture + industry + construction
    + services). If any part is missing for a region, its shares stay empty."""
    df = keep_eu27_nuts2(table)
    df = df[(df["wstatus"] == "EMP") & (df["unit"] == "THS") & (df["TIME_PERIOD"] == str(year))].copy()
    df["v"] = to_number(df["OBS_VALUE"])
    jobs = df.pivot(index="geo", columns="nace_r2", values="v")
    all_codes = sum(SECTORS.values(), [])
    total = jobs[all_codes].sum(axis=1, min_count=len(all_codes))
    out = pd.DataFrame(index=jobs.index)
    for sector, codes in SECTORS.items():
        out[f"share_{sector}_{year}_pct"] = (jobs[codes].sum(axis=1, min_count=len(codes)) / total * 100).round(2)
    return out


def build_region_summary(wide: pd.DataFrame, sector_table: pd.DataFrame) -> pd.DataFrame:
    b, b2, e, f = BASE_YEAR, ALT_BASE_YEAR, END_YEAR, SIGMA_FULL_FROM
    wide = wide.copy()
    wide["year"] = wide["year"].astype(int)
    out = wide.drop_duplicates("geo").set_index("geo")[["geo_label", "country"]].copy()

    # Levels in the start and end years
    for y in (b, b2, e):
        out[f"gdp_pps_per_head_{y}"] = value_in_year(wide, "gdp_pps_per_head", y)
    for y in (b, e):
        out[f"gdp_pps_index_eu100_{y}"] = value_in_year(wide, "gdp_pps_index_eu100", y)
        out[f"population_thousand_{y}"] = value_in_year(wide, "population_thousand", y)
    out[f"population_thousand_{b2}"] = value_in_year(wide, "population_thousand", b2)

    # Real growth of GDP per head, from 2000 (headline) and from 2003 (check run)
    index = {y: value_in_year(wide, "real_gdp_index_2020", y) for y in (b, b2, e)}
    pop = {y: value_in_year(wide, "population_thousand", y) for y in (b, b2, e)}
    for start in (b, b2):
        out[f"real_gdp_per_head_growth_{start}_{e}_pct_per_year"] = [
            round(real_growth_per_head(index[start].get(g), index[e].get(g),
                                       pop[start].get(g), pop[e].get(g), e - start), 4)
            for g in out.index]

    # Income group in 2000, with the EU cohesion policy thresholds (75% and 100% of the EU average)
    eu_index = out[f"gdp_pps_index_eu100_{b}"]
    out[f"income_group_{b}"] = pd.cut(eu_index, bins=[-1, 75, 100, 10_000], right=False,
                                      labels=["below 75% of EU", "75-100% of EU", "above 100% of EU"]).astype(object)
    out.loc[eu_index.isna(), f"income_group_{b}"] = ""

    # Sector structure in 2000
    out = out.join(sector_shares(sector_table, SECTOR_YEAR))

    # Flags: 1 = the region has all the data a test needs, 0 = leave it out of that test
    pps = wide.pivot(index="geo", columns="year", values="gdp_pps_per_head")
    out[f"in_sigma_balanced_{b}_{e}"] = pps[list(range(b, e + 1))].notna().all(axis=1).reindex(out.index).astype(int)
    out[f"in_sigma_full_{f}_{e}"] = pps[list(range(f, e + 1))].notna().all(axis=1).reindex(out.index).astype(int)
    for start in (b, b2):
        growth = out[f"real_gdp_per_head_growth_{start}_{e}_pct_per_year"]
        out[f"in_beta_base_{start}"] = (out[f"gdp_pps_per_head_{start}"].notna() & growth.notna()).astype(int)

    order = (["geo_label", "country"]
             + [f"gdp_pps_per_head_{y}" for y in (b, b2, e)]
             + [f"gdp_pps_index_eu100_{y}" for y in (b, e)]
             + [f"population_thousand_{y}" for y in (b, b2, e)]
             + [f"real_gdp_per_head_growth_{y}_{e}_pct_per_year" for y in (b, b2)]
             + [f"income_group_{b}"]
             + [c for c in out.columns if c.startswith("share_")]
             + [c for c in out.columns if c.startswith("in_")])
    return out[order].reset_index()


# =====================================================================================================
# STEP 9: quality checks
# =====================================================================================================

def quality_checks(wide: pd.DataFrame, long: pd.DataFrame, summary: pd.DataFrame, regions: list[str]) -> None:
    def check(condition: bool, text: str) -> None:
        if not condition:
            raise CleaningError("Quality check failed: " + text)
        log(f"  OK  {text}")

    n_years = LAST_YEAR - FIRST_YEAR + 1
    check(len(regions) == 244, "244 EU-27 NUTS2 regions (NUTS 2024)")
    check(set(wide["country"]) == EU27, "all 27 EU countries are present")
    check(len(wide) == len(regions) * n_years, f"wide panel has one row per region and year ({len(wide):,})")
    check(not wide.duplicated(["geo", "year"]).any(), "no duplicate region-year rows")
    check(long["value"].notna().all(), "the long table holds only real values (no empty rows)")
    check(len(long) == int(wide[[s['indicator'] for s in INDICATORS]].notna().sum().sum()),
          "long and wide tables hold the same number of values")
    check(len(summary) == len(regions), "region summary has one row per region")
    shares = summary[[c for c in summary.columns if c.startswith("share_")]].dropna()
    check(((shares.sum(axis=1) - 100).abs() < 0.05).all(), "sector shares add up to 100% for every region")
    idx = wide["gdp_pps_index_eu100"].dropna()
    check(bool(((idx > 0) & (idx < 400)).all()), "GDP per head index is between 0 and 400% of the EU average")
    for col, expected in [("in_sigma_balanced_2000_2024", 224), ("in_sigma_full_2012_2024", 243),
                          ("in_beta_base_2000", 232), ("in_beta_base_2003", 235)]:
        check(int(summary[col].sum()) == expected, f"{col}: {expected} regions")


# =====================================================================================================
# MAIN: run all steps in order
# =====================================================================================================

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean the raw Eurostat data for Project C.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="folder for the cleaned files")
    out_dir = parser.parse_args(argv).out

    needed = sorted({s["dataset"] for s in INDICATORS} | {SECTOR_TABLE})

    log(f"Step 1: checking the raw files of snapshot {SNAPSHOT}")
    verify_raw_files(RAW_DIR, needed)

    log("Step 2: reading the raw files (all columns as text)")
    tables = {code: read_raw(code) for code in needed}
    for code, df in tables.items():
        log(f"  {code:<18} {len(df):>10,} rows")
    labels = load_labels()

    log("Step 3 and 4: keeping EU-27 NUTS2 regions and fixing the region list")
    regions = region_list(tables)
    log(f"  {len(regions)} regions from {REGION_REFERENCE_TABLE} (NUTS 2024)")

    log(f"Step 5: one measure per indicator, years {FIRST_YEAR}-{LAST_YEAR}")
    parts, info = [], []
    for spec in INDICATORS:
        part, meta = extract_indicator(tables, spec, regions)
        parts.append(part)
        info.append(meta)
        left_out = f", old codes left out: {meta['old_nuts_codes_left_out']}" if meta["old_nuts_codes_left_out"] else ""
        log(f"  {meta['indicator']:<26} {meta['n_values']:>5,} values, {meta['n_regions_with_any_value']} regions{left_out}")

    log("Step 6: building the long table and the wide panel")
    long = build_long(parts, labels)
    wide = build_wide(long, regions, labels)
    log(f"  long: {len(long):,} rows   wide: {len(wide):,} rows")

    log("Step 7: building the region summary")
    summary = build_region_summary(wide, tables[SECTOR_TABLE])
    for col in [c for c in summary.columns if c.startswith("in_")]:
        log(f"  {col:<30} {int(summary[col].sum())} regions")

    log(f"Step 8: saving the cleaned files to {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    wide.to_csv(out_dir / "core_panel_wide.csv", index=False)
    long.to_csv(out_dir / "core_panel_long.csv", index=False)
    pd.DataFrame(info).to_csv(out_dir / "core_indicators.csv", index=False)
    summary.to_csv(out_dir / "region_summary.csv", index=False)
    (out_dir / "SNAPSHOT.txt").write_text(f"Built from raw snapshot {SNAPSHOT}\n", encoding="utf-8")

    log("Step 9: quality checks")
    quality_checks(wide, long, summary, regions)

    log("Done. All checks passed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CleaningError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
