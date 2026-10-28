"""Stage 3b: region-by-year coverage for the candidate indicators.

Purpose:  show, before any modelling decision, which EU-27 NUTS2 regions have values in which
          years. This is the evidence for decisions D1 (population), D2 (window) and D4 (NUTS).
Inputs:   raw snapshot + the [[coverage]] targets in config/datasets.toml
          optional _external/nuts2_reference.csv (column "code") for the chosen NUTS version
Outputs (per target, in 3_report_data_cleaning/evidence/coverage/):
          <name>_matrix.csv       one row per NUTS2 code, one column per year: 1 = value present, 0 = not
          <name>_by_country.csv   per country and year: regions with a value / regions ever seen
          <name>_summary.json     counts, gaps, codes seen only in some years, reference-list comparison
Rules:    the matrix records PRESENCE only; values are never filled, imputed or zeroed here.
          A filter on a dimension or value that does not exist stops the run (no silent empty output).
          After filtering, (geo, year) must be unique; otherwise the run stops and names the
          dimensions that still vary, so a missing filter cannot double-count observations.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd

from .schema import classify_geo, dimension_columns, parse_flags, parse_values


class CoverageError(ValueError):
    pass


def apply_filters(df: pd.DataFrame, filters: dict[str, str], label: str) -> pd.DataFrame:
    dims = dimension_columns(df)
    for dim, value in filters.items():
        if dim not in df.columns:
            raise CoverageError(f"{label}: filter dimension '{dim}' not in data; dimensions are {dims}")
        if not (df[dim] == value).any():
            available = sorted(df[dim].unique().tolist())[:40]
            raise CoverageError(f"{label}: value '{value}' not found in '{dim}'; available: {available}")
        df = df[df[dim] == value]
    return df


def restrict_to_nuts2(df: pd.DataFrame, countries: set[str]) -> tuple[pd.DataFrame, dict]:
    if "geo" not in df.columns:
        raise CoverageError("dataset has no 'geo' dimension")
    geo_levels = pd.Series({g: classify_geo(g, countries) for g in df["geo"].unique()}, dtype=object)
    levels = df["geo"].map(geo_levels)
    excluded_levels = geo_levels[geo_levels != "nuts2"]
    info = {
        "n_geo_codes_excluded": int(excluded_levels.size),
        "excluded_by_level": excluded_levels.value_counts().to_dict(),
        "extra_regio_codes_excluded": sorted(excluded_levels[excluded_levels == "nuts2_extra_regio"].index.tolist()),
        "not_regionalised_codes_excluded": sorted(excluded_levels[excluded_levels == "nuts2_not_regionalised"].index.tolist()),
    }
    return df[levels == "nuts2"].copy(), info


def check_unique_geo_year(df: pd.DataFrame, label: str) -> None:
    dup = df.duplicated(subset=["geo", "TIME_PERIOD"], keep=False)
    if dup.any():
        varying = [d for d in dimension_columns(df) if d != "geo" and df.loc[dup, d].nunique() > 1]
        raise CoverageError(
            f"{label}: {int(dup.sum())} rows share a (geo, year) key after filtering. "
            f"Add a filter for: {varying or 'unknown; inspect schema output'}")


def build_coverage(df: pd.DataFrame, filters: dict, countries: set[str], label: str,
                   reference_codes: set[str] | None = None) -> dict:
    filtered = apply_filters(df, filters, label)
    nuts2, excl_info = restrict_to_nuts2(filtered, countries)
    check_unique_geo_year(nuts2, label)

    values, unparseable = parse_values(nuts2["OBS_VALUE"])
    nuts2["has_value"] = values.notna().astype(int)
    if "OBS_FLAG" in nuts2.columns:
        nuts2["flags"] = nuts2["OBS_FLAG"].map(lambda f: "".join(sorted(parse_flags(f))))
    else:
        nuts2["flags"] = ""

    matrix = (nuts2.pivot(index="geo", columns="TIME_PERIOD", values="has_value")
              .reindex(sorted(nuts2["geo"].unique()))
              .fillna(0).astype(int))   # 0 here means "no row or empty value", not a data value of zero
    matrix = matrix.reindex(sorted(matrix.columns), axis=1)
    years = list(matrix.columns)

    country = pd.Index(matrix.index.str[:2], name="country")
    counts = matrix.groupby(country).sum()
    by_country = counts.reset_index().melt(id_vars="country", var_name="year",
                                           value_name="n_regions_with_value")
    by_country["n_regions_seen_ever"] = by_country["country"].map(matrix.groupby(country).size())
    by_country = by_country.sort_values(["country", "year"]).reset_index(drop=True)
    by_country["share_with_value"] = (by_country["n_regions_with_value"] / by_country["n_regions_seen_ever"]).round(3)

    n_years_with_value = matrix.sum(axis=1)
    first_year = matrix.apply(lambda r: next((y for y in years if r[y] == 1), None), axis=1)
    last_year = matrix.apply(lambda r: next((y for y in reversed(years) if r[y] == 1), None), axis=1)
    # codes whose values stop early or start late often signal a NUTS version change
    partial = n_years_with_value[(n_years_with_value > 0) & (n_years_with_value < len(years))]
    never = n_years_with_value[n_years_with_value == 0]

    full_by_year = {y: int(matrix[y].sum()) for y in years}
    summary = {
        "name": label,
        "filters": filters,
        "n_nuts2_codes": int(matrix.shape[0]),
        "years": [years[0], years[-1]] if years else [],
        "regions_with_value_by_year": full_by_year,
        "n_codes_with_value_every_year": int((n_years_with_value == len(years)).sum()),
        "codes_with_partial_years": {g: {"first": first_year[g], "last": last_year[g],
                                         "n_years": int(partial[g])} for g in partial.index},
        "codes_never_with_value": sorted(never.index.tolist()),
        "n_unparseable_values": int(unparseable.sum()),
        "flag_letters_on_values": dict(sorted(Counter(
            "".join(nuts2.loc[nuts2["has_value"] == 1, "flags"])).items())),
        "geo_exclusions": excl_info,
    }
    if reference_codes is not None:
        data_codes = set(matrix.index)
        summary["reference_comparison"] = {
            "n_reference_codes": len(reference_codes),
            "in_data_not_in_reference": sorted(data_codes - reference_codes),
            "in_reference_not_in_data": sorted(reference_codes - data_codes),
        }
    return {"matrix": matrix, "by_country": by_country, "summary": summary}


def load_reference_codes(path: Path, countries: set[str]) -> set[str] | None:
    if not path.exists():
        return None
    ref = pd.read_csv(path, dtype=str, keep_default_na=False)
    if "code" not in ref.columns:
        raise CoverageError(f"{path} needs a column named 'code'")
    codes = {c.strip() for c in ref["code"] if classify_geo(c.strip(), countries) == "nuts2"}
    if not codes:
        raise CoverageError(f"{path} contains no EU-27 NUTS2 codes")
    return codes


def write_coverage(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    name = result["summary"]["name"]
    result["matrix"].to_csv(out_dir / f"{name}_matrix.csv")
    result["by_country"].to_csv(out_dir / f"{name}_by_country.csv", index=False)
    (out_dir / f"{name}_summary.json").write_text(
        json.dumps(result["summary"], indent=2, default=str), encoding="utf-8")
