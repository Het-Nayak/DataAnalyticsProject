"""Stage 3: read raw SDMX-CSV safely and profile its schema before any cleaning.

Purpose:  understand each dataset (dimensions, codes, units, years, flags, missingness,
          duplicate keys, geographic levels) so cleaning rules are based on evidence.
Inputs:   1_raw_data/<snapshot>/<code>/data.csv.gz and structure.xml (or labels.json)
Outputs:  3_report_data_cleaning/evidence/schema_<code>.json
          3_report_data_cleaning/evidence/schema_summary.md
Key rules:
  * Every column is read as text. Region codes, NACE codes and years stay exactly as published.
    pandas' default NA handling is OFF, so a code such as "NA" is never turned into a missing value.
  * OBS_VALUE is parsed separately. Empty strings become missing. Non-empty values that do not
    parse as numbers are COUNTED and reported, never silently dropped or zero-filled.
  * Eurostat status flags (e.g. "p" provisional, "b" break) are kept as text and split into letters.
"""

from __future__ import annotations

import gzip
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pandas as pd

NON_DIMENSION_COLUMNS = {"DATAFLOW", "LAST UPDATE", "TIME_PERIOD", "OBS_VALUE", "OBS_FLAG", "CONF_STATUS"}
_GEO_PATTERN = re.compile(r"^[A-Z]{2}[A-Z0-9]{0,3}$")


class SchemaError(ValueError):
    pass


# --- reading ------------------------------------------------------------------------------

def read_raw_csv(path: Path) -> pd.DataFrame:
    """Read SDMX-CSV with every column as text and no automatic NA conversion."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as fh:
        df = pd.read_csv(fh, dtype=str, keep_default_na=False, na_values=[])
    missing = [c for c in ("TIME_PERIOD", "OBS_VALUE") if c not in df.columns]
    if missing:
        raise SchemaError(f"{path}: required SDMX-CSV columns missing: {missing}; found {list(df.columns)}")
    return df


def dimension_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in NON_DIMENSION_COLUMNS]


def parse_values(raw: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Return (numeric values, mask of non-empty strings that failed to parse)."""
    stripped = raw.fillna("").astype(str).str.strip()
    numeric = pd.to_numeric(stripped.where(stripped != ""), errors="coerce")
    unparseable = (stripped != "") & numeric.isna()
    return numeric, unparseable


def parse_flags(flag: str | None) -> set[str]:
    """'bp' -> {'b', 'p'}; '' or None -> set(). Eurostat combines single-letter flags."""
    if flag is None:
        return set()
    return {ch for ch in str(flag).strip() if ch.isalpha()}


def classify_geo(code: str, countries: set[str]) -> str:
    """Classify a geo code by NUTS level using code length (country=2, NUTS1=3, NUTS2=4, NUTS3=5).

    Codes outside the configured countries (e.g. EU27_2020, EA20, non-EU regions) are labelled so
    they can be excluded explicitly. 'Extra-regio' units (code ending in Z at that level, such as
    DEZZ) and 'not regionalised' units (ending in X, such as FRXX) are separated: they have no territory.
    """
    if not isinstance(code, str) or not _GEO_PATTERN.match(code):
        return "aggregate_or_other"
    if code[:2] not in countries:
        return "outside_scope"
    level = {2: "country", 3: "nuts1", 4: "nuts2", 5: "nuts3"}[len(code)]
    if len(code) > 2 and code[2:].strip("Z") == "":
        return f"{level}_extra_regio"
    if len(code) > 2 and code[2:].strip("X") == "":
        return f"{level}_not_regionalised"   # e.g. FRXX, HUXX: values Eurostat could not assign to a region
    return level


# --- structure (code lists) ---------------------------------------------------------------

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_codelists(xml_path: Path) -> dict[str, dict[str, str]]:
    """Return {codelist_id: {code: english_label}} from an SDMX-ML 2.1 structure message."""
    if not Path(xml_path).exists():
        return {}
    tree = ET.parse(xml_path)
    out: dict[str, dict[str, str]] = {}
    for el in tree.iter():
        if _local(el.tag) != "Codelist":
            continue
        codes: dict[str, str] = {}
        for code_el in el:
            if _local(code_el.tag) != "Code":
                continue
            label = ""
            for name in code_el:
                if _local(name.tag) == "Name":
                    lang = name.attrib.get("{http://www.w3.org/XML/1998/namespace}lang", "")
                    if lang == "en" or not label:
                        label = (name.text or "").strip()
            codes[code_el.attrib.get("id", "")] = label
        out[el.attrib.get("id", "")] = codes
    return out


def load_codelists(snap: Path, code: str) -> dict[str, dict[str, str]]:
    """Code lists for one dataset: its structure.xml if present, else the snapshot-level labels.json
    (written when a snapshot is assembled from files downloaded by hand, see scripts/import_downloads.py)."""
    xml = Path(snap) / code / "structure.xml"
    if xml.exists():
        return parse_codelists(xml)
    labels = Path(snap) / "labels.json"
    if labels.exists():
        return json.loads(labels.read_text(encoding="utf-8"))["codelists"]
    return {}


# --- profiling ----------------------------------------------------------------------------

def profile_dataset(df: pd.DataFrame, countries: set[str], max_listed: int = 60) -> dict:
    dims = dimension_columns(df)
    values, unparseable = parse_values(df["OBS_VALUE"])
    key_cols = dims + ["TIME_PERIOD"]
    dup_mask = df.duplicated(subset=key_cols, keep=False)

    dimension_info = {}
    for d in dims:
        counts = df[d].value_counts()
        dimension_info[d] = {
            "n_distinct": int(counts.size),
            "values": counts.index.tolist()[:max_listed] if d != "geo" else None,
            "truncated": bool(counts.size > max_listed) if d != "geo" else None,
        }

    profile = {
        "n_rows": int(len(df)),
        "columns": list(df.columns),
        "dimensions": dims,
        "observation_key": key_cols,
        "dimension_info": dimension_info,
        "time_periods": {
            "min": df["TIME_PERIOD"].min() if len(df) else None,
            "max": df["TIME_PERIOD"].max() if len(df) else None,
            "n_distinct": int(df["TIME_PERIOD"].nunique()),
        },
        "values": {
            "n_with_value": int(values.notna().sum()),
            "n_empty": int((df["OBS_VALUE"].str.strip() == "").sum()),
            "n_unparseable": int(unparseable.sum()),
            "unparseable_examples": df.loc[unparseable, "OBS_VALUE"].head(10).tolist(),
            "n_negative": int((values < 0).sum()),
        },
        "duplicate_keys": {"n_rows_in_duplicate_keys": int(dup_mask.sum())},
        "last_update_values": sorted(df["LAST UPDATE"].unique().tolist())[:5] if "LAST UPDATE" in df else [],
    }

    if "OBS_FLAG" in df.columns:
        letter_counts = Counter()
        for f in df["OBS_FLAG"]:
            letter_counts.update(parse_flags(f))
        profile["flags"] = {
            "raw_flag_strings": df["OBS_FLAG"].replace("", "<none>").value_counts().head(30).to_dict(),
            "letters": dict(sorted(letter_counts.items())),
        }

    if "geo" in df.columns:
        geo_levels = df["geo"].drop_duplicates().map(lambda g: classify_geo(g, countries))
        profile["geo"] = {
            "n_distinct": int(df["geo"].nunique()),
            "codes_by_level": geo_levels.value_counts().to_dict(),
        }
    return profile


def write_profile(code: str, profile: dict, codelists: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    # attach English labels for small dimensions (e.g. unit, age, sex, na_item)
    labels = {}
    for d, info in profile["dimension_info"].items():
        cl = codelists.get(d.upper()) or next(
            (v for k, v in codelists.items() if k.upper().endswith("_" + d.upper())), None)
        if cl and info["values"]:
            labels[d] = {v: cl.get(v, "") for v in info["values"]}
    profile = {**profile, "labels": labels}
    path = out_dir / f"schema_{code}.json"
    path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def summary_markdown(snapshot_id: str, profiles: dict[str, dict]) -> str:
    lines = [f"# Schema summary, snapshot {snapshot_id}", "",
             "Generated by `python -m euconv schema`. All counts come from the raw files in this snapshot.", ""]
    for code, p in profiles.items():
        lines += [f"## {code}", "",
                  f"- Rows: {p['n_rows']:,}",
                  f"- Dimensions: {', '.join(p['dimensions'])}",
                  f"- Years: {p['time_periods']['min']} to {p['time_periods']['max']} "
                  f"({p['time_periods']['n_distinct']} periods)",
                  f"- Values present: {p['values']['n_with_value']:,}; empty: {p['values']['n_empty']:,}; "
                  f"unparseable: {p['values']['n_unparseable']:,}",
                  f"- Rows sharing a duplicate key: {p['duplicate_keys']['n_rows_in_duplicate_keys']:,}"]
        if "flags" in p:
            lines.append(f"- Flag letters: {p['flags']['letters'] or 'none'}")
        if "geo" in p:
            lines.append(f"- Geo codes by level: {p['geo']['codes_by_level']}")
        for d, info in p["dimension_info"].items():
            if d in ("geo", "freq"):
                continue
            shown = ", ".join(info["values"] or [])
            more = " (list truncated)" if info["truncated"] else ""
            lines.append(f"- `{d}` ({info['n_distinct']} values): {shown}{more}")
        lines.append("")
    return "\n".join(lines)
