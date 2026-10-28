"""Stage 3c: readable EU-27 NUTS2 extracts, one CSV per dataset.

Purpose:  give the team a first, honest working file per dataset: only EU-27 NUTS2 regions, every
          other dimension kept, codes AND English labels side by side, value as a number, flags kept.
Inputs:   raw snapshot (data.csv.gz + structure.xml per dataset)
Outputs:  _intermediate/<code>_eu27_nuts2.csv (not kept in git)
          3_report_data_cleaning/evidence/extract_row_counts.csv  (rows before and after each filter)
What it does NOT do (on purpose, these wait for team decisions):
  * no NUTS harmonisation: codes are as published, so the same region may appear under an old and a
    new code; check coverage/<name>_summary.json -> codes_with_partial_years
  * no imputation, no unit conversion, no outlier removal
Rules:    empty values stay empty; unparseable values are kept as empty in 'value' but the original
          text stays in 'value_raw'; rows are never dropped except by the two documented filters
          (geo level = NUTS2, country in the configured EU-27 list).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import classify_geo, dimension_columns, load_codelists, parse_values, read_raw_csv


def _codelist_for(dim: str, codelists: dict[str, dict[str, str]]) -> dict[str, str]:
    return codelists.get(dim.upper()) or next(
        (v for k, v in codelists.items() if k.upper().endswith("_" + dim.upper())), {})


def build_extract(df: pd.DataFrame, codelists: dict, countries: set[str]) -> tuple[pd.DataFrame, dict]:
    counts = {"rows_raw": len(df)}
    dims = dimension_columns(df)
    geo_level = pd.Series({g: classify_geo(g, countries) for g in df["geo"].unique()}, dtype=object)
    df = df[df["geo"].map(geo_level) == "nuts2"].copy()
    counts["rows_eu27_nuts2"] = len(df)

    values, bad = parse_values(df["OBS_VALUE"])
    out = pd.DataFrame(index=df.index)
    out["geo"] = df["geo"]
    out["geo_label"] = df["geo"].map(_codelist_for("geo", codelists)).fillna("")
    out["country"] = df["geo"].str[:2]
    for d in dims:
        if d == "geo":
            continue
        out[d] = df[d]
        labels = _codelist_for(d, codelists)
        if labels:
            out[f"{d}_label"] = df[d].map(labels).fillna("")
    out["year"] = df["TIME_PERIOD"]
    out["value"] = values
    out["value_raw"] = df["OBS_VALUE"]
    out["flag"] = df["OBS_FLAG"] if "OBS_FLAG" in df.columns else ""
    flag_labels = codelists.get("OBS_FLAG", {})
    if flag_labels and "OBS_FLAG" in df.columns:
        out["flag_label"] = df["OBS_FLAG"].map(flag_labels).fillna("")
    if "CONF_STATUS" in df.columns:
        out["conf_status"] = df["CONF_STATUS"]

    counts["rows_with_value"] = int(values.notna().sum())
    counts["rows_empty_value"] = int((df["OBS_VALUE"].str.strip() == "").sum())
    counts["rows_unparseable_value"] = int(bad.sum())
    counts["n_regions"] = int(out["geo"].nunique())
    counts["years"] = f"{out['year'].min()}-{out['year'].max()}" if len(out) else ""
    # Drop columns that carry no information in this dataset (recorded in counts, so it is traceable)
    dropped = []
    if counts["rows_unparseable_value"] == 0:
        dropped.append("value_raw")
    if "conf_status" in out.columns and (out["conf_status"].fillna("") == "").all():
        dropped.append("conf_status")
    if "freq" in out.columns and set(out["freq"]) == {"A"}:
        dropped += [c for c in ("freq", "freq_label") if c in out.columns]
    out = out.drop(columns=dropped)
    counts["columns_dropped_as_constant_or_empty"] = " ".join(dropped)
    sort_cols = [c for c in out.columns if c in dims and c != "geo"] + ["geo", "year"]
    return out.sort_values(sort_cols).reset_index(drop=True), counts


def run_extracts(snap: Path, codes: list[str], countries: set[str], out_dir: Path, report_dir: Path) -> pd.DataFrame:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for code in codes:
        df = read_raw_csv(snap / code / "data.csv.gz")
        codelists = load_codelists(snap, code)
        extract, counts = build_extract(df, codelists, countries)
        extract.to_csv(out_dir / f"{code}_eu27_nuts2.csv", index=False, encoding="utf-8")
        rows.append({"dataset": code, **counts})
    table = pd.DataFrame(rows)
    report_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(report_dir / "extract_row_counts.csv", index=False)
    return table
