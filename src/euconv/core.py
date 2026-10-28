"""Stage: small analysis-ready core panel.

Purpose:  one compact file the whole team can open in Excel: the few indicators the convergence
          analysis needs, already filtered to a single measure each, for one consistent set of regions.
Inputs:   raw snapshot; [[core]] entries and [core_settings] in config/datasets.toml
Outputs:  2_cleaned_data/core_panel_wide.csv   one row per region and year, one column per indicator
          2_cleaned_data/core_panel_long.csv   same values, one row per value, with Eurostat flags
          2_cleaned_data/core_indicators.csv   indicator dictionary + coverage counts
Rules:    region set = NUTS2 codes of the reference dataset (GDP, NUTS 2024). Values from other tables under
          older NUTS codes are NOT mapped yet; they are counted in core_indicators.csv and left out.
          Missing stays missing. Filters must leave one value per region and year, otherwise the run stops.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .coverage import apply_filters, check_unique_geo_year, restrict_to_nuts2
from .schema import load_codelists, parse_values, read_raw_csv


def build_core(snap: Path, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    countries = set(cfg["project"]["countries"])
    settings = cfg["core_settings"]
    ref_code = settings["region_reference"]
    cache: dict[str, pd.DataFrame] = {}

    def load(code):
        if code not in cache:
            cache[code] = read_raw_csv(snap / code / "data.csv.gz")
        return cache[code]

    ref, _ = restrict_to_nuts2(load(ref_code), countries)
    regions = sorted(ref["geo"].unique())
    geo_labels = load_codelists(snap, ref_code).get("GEO", {})
    flag_labels = load_codelists(snap, ref_code).get("OBS_FLAG", {})

    parts, info = [], []
    for spec in cfg["core"]:
        df = apply_filters(load(spec["dataset"]), spec["filters"], spec["indicator"])
        df, _ = restrict_to_nuts2(df, countries)
        check_unique_geo_year(df, spec["indicator"])
        outside = sorted(set(df["geo"]) - set(regions))
        df = df[df["geo"].isin(regions)]
        y = df["TIME_PERIOD"].astype(int)
        df = df[(y >= int(settings.get("first_year", 0))) & (y <= int(settings.get("last_year", 9999)))]
        values, _ = parse_values(df["OBS_VALUE"])
        part = pd.DataFrame({"geo": df["geo"].values, "year": df["TIME_PERIOD"].values,
                             "indicator": spec["indicator"], "value": values.values,
                             "flag": df.get("OBS_FLAG", pd.Series("", index=df.index)).values})
        part = part[part["value"].notna()]
        parts.append(part)
        info.append({"indicator": spec["indicator"], "label": spec["label"], "dataset": spec["dataset"],
                     "filters": "; ".join(f"{k}={v}" for k, v in spec["filters"].items()),
                     "years": f"{part['year'].min()}-{part['year'].max()}",
                     "n_values": len(part), "n_regions_with_any_value": part["geo"].nunique(),
                     "old_nuts_codes_left_out": " ".join(outside)})

    long = pd.concat(parts, ignore_index=True)
    long.insert(1, "geo_label", long["geo"].map(geo_labels).fillna(""))
    long.insert(2, "country", long["geo"].str[:2])
    long["flag"] = long["flag"].fillna("")
    long["flag_label"] = long["flag"].map(flag_labels).fillna("")
    long = long.sort_values(["indicator", "geo", "year"]).reset_index(drop=True)

    order = [s["indicator"] for s in cfg["core"]]
    wide = long.pivot(index=["geo", "year"], columns="indicator", values="value").reindex(columns=order)
    years = sorted(long["year"].unique())
    full = pd.MultiIndex.from_product([regions, years], names=["geo", "year"])
    wide = wide.reindex(full).reset_index()   # every region-year row present; missing stays empty
    wide.insert(1, "geo_label", wide["geo"].map(geo_labels).fillna(""))
    wide.insert(2, "country", wide["geo"].str[:2])
    return wide, long, pd.DataFrame(info)


def run_core(snap: Path, cfg: dict, out_dir: Path) -> pd.DataFrame:
    wide, long, info = build_core(snap, cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    wide.to_csv(out_dir / "core_panel_wide.csv", index=False)
    long.to_csv(out_dir / "core_panel_long.csv", index=False)
    info.to_csv(out_dir / "core_indicators.csv", index=False)
    return info
