# Data dictionary

Version 0.1, 19 Oct 2026. Covers the raw layer only. Fields marked "to confirm" must be checked
against `reports/data_quality/<snapshot>/schema_summary.md` after the first real download.

## Raw layer: Eurostat SDMX-CSV

| Column | Type kept as | Meaning |
| --- | --- | --- |
| DATAFLOW | text | Agency, dataset and version, e.g. `ESTAT:NAMA_10R_2GDP(1.0)` (format to confirm) |
| LAST UPDATE | text | When Eurostat last updated the dataset |
| freq | text | Frequency; `A` = annual |
| unit, age, sex, na_item, nace_r2, ... | text | Dataset-specific dimensions; listed per dataset in the schema output |
| geo | text | Region code. Never converted, trimmed of meaning, or matched by name |
| TIME_PERIOD | text | Reference year as published |
| OBS_VALUE | text in raw, numeric after parsing | Observation. Empty = missing. Never zero-filled |
| OBS_FLAG | text | Status flag letters, possibly combined (e.g. `bp`); empty = no flag |

Observation key per dataset = all dimension columns + TIME_PERIOD. The schema stage reports any
duplicate keys.

## Geo code levels (rule used in code)

| Code length | Level | Example |
| --- | --- | --- |
| 2 | Country | AT |
| 3 | NUTS1 | AT1 |
| 4 | NUTS2 | AT11 |
| 5 | NUTS3 | AT111 |

Codes whose first two letters are not an EU-27 country (e.g. EU27_2020, EA20) are excluded as out of
scope. Codes ending in Z at their level (e.g. DEZZ) are "extra-regio" units without a territory and are
excluded from regional analysis. Greece is `EL`, not `GR`, in Eurostat.

## Status flags (to confirm against the OBS_FLAG code list in each structure file)

Commonly used Eurostat letters: b break in time series, c confidential, d definition differs,
e estimated, f forecast, n not significant, p provisional, r revised, s Eurostat estimate,
u low reliability, z not applicable.

## Coverage outputs (in 3_report_data_cleaning/evidence/coverage/)

| File | Content |
| --- | --- |
| `<name>_matrix.csv` | Rows: NUTS2 codes. Columns: years. 1 = numeric value present, 0 = no row or empty value. Not data values |
| `<name>_by_country.csv` | country, year, n_regions_with_value, n_regions_seen_ever, share_with_value |
| `<name>_summary.json` | Filters, region counts by year, codes with partial years, flags, exclusions, reference comparison |

## Final analysis files

The columns of the final files (`core_panel_wide.csv`, `region_summary.csv`, `core_panel_long.csv`) are
described in [2_cleaned_data/README.md](../2_cleaned_data/README.md).
