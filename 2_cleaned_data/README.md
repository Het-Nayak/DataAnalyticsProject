# 2. Cleaned data

The analysis-ready data: 244 EU regions (NUTS2, 2024 boundaries), years 2000-2024, built from the raw files in
`1_raw_data/` (snapshot `20261022T122700Z`, see `SNAPSHOT.txt`). Every value is an original Eurostat value;
nothing was estimated or set to zero. An empty cell means Eurostat has no value.

Which columns matter for which research question: see
[Report 2](../4_report_data_for_research_questions/REPORT_2_DATA_FOR_RESEARCH_QUESTIONS.md).
How the files were made and checked: see [Report 1](../3_report_data_cleaning/REPORT_1_DATA_CLEANING.md).

## Files

| File | Rows | Use it for |
| --- | --- | --- |
| `core_panel_wide.csv` | 6,100 (244 regions x 25 years) | Trends over time, dispersion (sigma-convergence), charts |
| `region_summary.csv` | 244 (one per region) | Catch-up test (beta-convergence), grouping regions, exceptions; contains the test flags |
| `core_panel_long.csv` | 46,797 | Same values as the panel, one row per value, with Eurostat quality flags |
| `core_indicators.csv` | 8 | Source dataset and exact filter behind each indicator column |

## Columns of `core_panel_wide.csv`

| Column | Meaning | Unit | Source (Eurostat dataset, filter) |
| --- | --- | --- | --- |
| `geo` | NUTS2 region code (NUTS 2024), e.g. AT11 | code | |
| `geo_label` | Region name as published by Eurostat | text | |
| `country` | Country code (first two letters of `geo`); Greece is EL | code | |
| `year` | Reference year | 2000-2024 | |
| `gdp_pps_per_head` | GDP per inhabitant in purchasing power standards | PPS (EU27 from 2020) | `nama_10r_2gdp`, unit PPS_EU27_2020_HAB |
| `gdp_pps_index_eu100` | Same, as % of the EU-27 average that year | EU-27 = 100 | `nama_10r_2gdp`, unit PPS_HAB_EU27_2020 |
| `gdp_eur_per_head` | GDP per inhabitant at current prices | euro | `nama_10r_2gdp`, unit EUR_HAB |
| `real_gdp_growth_pct` | Real GDP growth on the previous year (total GDP, not per head) | % | `nama_10r_2gvagr`, B1GQ, PCH_PRE |
| `real_gdp_index_2020` | Real GDP volume index | 2020 = 100 | `nama_10r_2gvagr`, B1GQ, I20 |
| `population_thousand` | Average population used by Eurostat for GDP per head | thousand persons | `nama_10r_3popgdp` |
| `employment_rate_20_64` | Employed persons aged 20-64 as % of all persons aged 20-64 | % | `lfst_r_lfe2emprt`, sex T, age Y20-64 |
| `youth_unemployment_15_29` | Unemployed aged 15-29 as % of the labour force aged 15-29 (not of all young people) | % | `yth_empl_110`, sex T, age Y15-29 |

## Columns of `region_summary.csv`

| Column | Meaning | Unit |
| --- | --- | --- |
| `geo`, `geo_label`, `country` | Region code, name, country | |
| `gdp_pps_per_head_2000`, `_2003`, `_2024` | GDP per head in PPS in the start years and the end year | PPS |
| `gdp_pps_index_eu100_2000`, `_2024` | GDP per head in PPS as % of EU average | EU-27 = 100 |
| `population_thousand_2000`, `_2003`, `_2024` | Population used for GDP per head | thousand persons |
| `real_gdp_per_head_growth_2000_2024_pct_per_year` | Average real growth of GDP per person, 2000-2024 | % per year (log) |
| `real_gdp_per_head_growth_2003_2024_pct_per_year` | Same, 2003-2024 (for the check run) | % per year (log) |
| `income_group_2000` | Below 75%, 75-100% or above 100% of the EU average in 2000 | category |
| `share_agriculture_2000_pct` | Jobs in agriculture, forestry and fishing (NACE A) | % of jobs |
| `share_industry_2000_pct` | Jobs in industry except construction (NACE B-E) | % of jobs |
| `share_construction_2000_pct` | Jobs in construction (NACE F) | % of jobs |
| `share_services_2000_pct` | Jobs in all services (NACE G-U) | % of jobs |
| `in_sigma_balanced_2000_2024` | 1 = use in the headline spread test (224 regions) | 0 or 1 |
| `in_sigma_full_2012_2024` | 1 = use in the spread check 2012-2024 (243 regions) | 0 or 1 |
| `in_beta_base_2000` | 1 = use in the headline catch-up test (232 regions) | 0 or 1 |
| `in_beta_base_2003` | 1 = use in the catch-up check from 2003 (235 regions) | 0 or 1 |

Real growth per head = ( ln(index 2024 / index 2000) - ln(population 2024 / population 2000) ) / 24 x 100.

## Columns of `core_panel_long.csv`

`geo`, `geo_label`, `country`, `year`, `indicator` (column name in the wide panel), `value`,
`flag` (Eurostat status letters, e.g. p, e, b, u) and `flag_label` (their meaning, e.g. "provisional").
Only rows with a value are included.
