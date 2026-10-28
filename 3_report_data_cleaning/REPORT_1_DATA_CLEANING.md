# Report 1: Data Cleaning Report

28 Oct 2026 · Prepared by Het (Data Preparation and Reproducibility) · [Shared online version](https://claude.ai/artifact/WG9MmdA53ukYodPXiNA6hN)

## Summary

We downloaded 8 Eurostat regional datasets (4,011,815 rows) and turned them into 2 analysis files: a panel of 244 EU regions x 25 years and a one-row-per-region summary. No Eurostat value was changed, estimated or set to zero; cleaning meant selecting, labelling, checking and documenting.

- **Raw data:** stored exactly as downloaded on 22 Oct 2026, with a checksum per file (folder `1_raw_data`).
- **Cleaned data:** 46,797 values for 8 indicators, plus the region summary with real growth per head, sector shares and test flags (folder `2_cleaned_data`).
- **Problems found and fixed:** mixed NUTS versions in the labour tables, codes without a territory, a hidden education breakdown, and gaps for Belgium, Romania and Mayotte (section 3).
- **Verification:** 10 checks on the real data plus 48 automated tests; a rebuild from the raw files reproduces the cleaned files byte for byte (section 5).

This report describes the process. Report 2 explains which of the cleaned data matters for each research question.

## 1. Raw data acquired

All 8 datasets come from Eurostat's official data service (SDMX 2.1 API) and were downloaded on 22 Oct 2026 at 12:27 UTC. They are stored unchanged in `1_raw_data/20261022T122700Z/`, together with `manifest.json` (download address, time, size and SHA-256 checksum of every file).

| Dataset | What it measures | Breakdowns inside | Rows | Years |
| --- | --- | --- | --- | --- |
| `nama_10r_2gdp` | GDP at current prices | 7 units (totals and per head, euro and PPS, % of EU) | 75,931 | 2000-2024 |
| `nama_10r_2gvagr` | GDP and gross value added in volume (real terms) | 2 items x 2 units (% change, index 2020 = 100) | 39,980 | 2000-2024 |
| `nama_10r_3popgdp` | Average population used for GDP per head | none | 42,409 | 2000-2024 |
| `demo_r_d2jan` | Population on 1 January | sex (3); total age only | 47,422 | 1990-2025 |
| `lfst_r_lfe2emprt` | Employment rate (Labour Force Survey) | sex (3) x 12 age groups | 436,176 | 1999-2025 |
| `lfst_r_lfu3rt` | Unemployment rate (Labour Force Survey) | 6 education levels x sex (3) x 10 age groups | 1,665,850 | 1999-2025 |
| `yth_empl_110` | Youth unemployment rate (Labour Force Survey) | 6 youth age groups x sex (3) | 218,088 | 1999-2025 |
| `nama_10r_3empers` | Employment by sector | 3 job statuses x 15 sector groups | 1,485,959 | 2000-2024 |
| **Total** |  |  | **4,011,815** |  |

**How the data was downloaded.** The AI workspace used for the pipeline is not allowed to contact Eurostat. The files were therefore downloaded in Chrome on Het's computer through 8 direct Eurostat links (compressed CSV), then copied into the pipeline without any change. Each link is recorded in the manifest, so anyone can download the same files again.

**Population table, total age only.** The full `demo_r_d2jan` table splits population by every single year of age (4.7 million values). Only the total age was requested from Eurostat, which is all the project needs.

**How the originals are protected.** The pipeline never writes into a raw snapshot folder and refuses to overwrite one. Every later step reads the raw files and writes its results elsewhere.

## 2. Cleaning steps

The pipeline runs seven steps in a fixed order; each reads the output of the one before and is written in Python under `src/euconv/`. Rows are only ever selected, never altered.

1. **Read safely.** Every column is read as text, so codes such as `NA` (Namibia) or `01` stay exactly as published. Values are converted to numbers separately; any value that is not a number is counted and reported (there were none).
2. **Profile each dataset.** For every table the pipeline lists its dimensions, units, years, flags, empty values and duplicate keys before any filtering (`schema_summary.md` in the evidence folder).
3. **Keep EU-27 NUTS2 regions only.** Codes are classified by length and country: whole countries, NUTS1 and NUTS3 regions, EU totals, non-EU regions and codes with no territory (ending ZZ or XX) are set aside.
4. **Measure coverage.** For each candidate indicator, a region-by-year table shows which values exist. This revealed the gaps and the old region codes (section 3).
5. **Select one version per indicator.** Each indicator is filtered to exactly one unit, sex, age group and education level, written in `config/datasets.toml`. If a filter leaves more than one value per region and year, the run stops with an error.
6. **Build the panel.** The 8 selected indicators are placed side by side for the 244 regions of the GDP table and the years 2000-2024. Empty cells stay empty.
7. **Build the region summary.** Start and end values, real growth per head, income group, sector shares in 2000 and the four test flags are computed from the panel. A value is computed only if all its inputs exist.

| After step | Rows or values |
| --- | --- |
| Raw download (8 datasets) | 4,011,815 rows |
| Step 3: EU-27 NUTS2 regions only | 1,556,371 rows |
| Steps 5-6: one version per indicator, 2000-2024, current region codes | 46,797 values in a 6,100-row panel |
| Step 7: region summary | 244 rows, 22 columns |

## 3. Problems found and how they were handled

Nine issues in the raw data could have distorted the results if they had gone unnoticed. Each was found by the profiling and coverage steps, and none required changing a value.

| Problem | Evidence | How it was handled |
| --- | --- | --- |
| Labour and population tables mix old and new region codes | 256 or 259 regions instead of 244; old codes such as IE01, IE02, HU10, LT00, PT16-PT18, SI01, SI02, HR04, NL31, NL33, EL11-EL25 | Only the 244 NUTS 2024 codes of the GDP table are kept; values under old codes are left out, not converted (decision 5) |
| Codes without a territory | DEZZ-type codes (extra-regio) and FRXX, HUXX (not regionalised) | Excluded; they describe activity Eurostat cannot place in a region |
| Unemployment table has a hidden education breakdown | `lfst_r_lfu3rt` holds 6 education levels; without a filter each region-year appears 6 times | The pipeline stops if a filter leaves duplicates; education = TOTAL would be required. The table was finally not used (next row) |
| Two tables give the same youth rate | `lfst_r_lfu3rt` and `yth_empl_110` identical on all 5,354 overlapping values | Kept `yth_empl_110`, the smaller and simpler table |
| GDP per head missing for some regions | Belgium 2000-2002, Romania 2002-2011, Mayotte 2000-2013 | Kept empty; region sets per test instead of estimates (decision 6) |
| GDP per head in PPS is not a growth measure | PPS values are at current prices; their change mixes real growth and inflation | Growth taken from Eurostat's real GDP index instead |
| Real growth is for total GDP, not per person | Eurostat publishes no regional real growth per head | Computed from the real GDP index and population (decision 4) |
| Many values carry warnings | 80% of real growth values estimated; breaks and low-reliability values in labour data | Flags kept next to every value, with plain-English labels, in `core_panel_long.csv` |
| Labour data reaches 1999 and 2025, GDP only 2000-2024 | Coverage tables | Panel limited to 2000-2024 so every indicator shares one window |

## 4. Gaps in the cleaned data

The cleaned panel has 48,800 cells (244 regions x 25 years x 8 indicators), of which 46,797 hold a value. Real GDP growth and the real GDP index are complete; GDP per head and the labour indicators are not.

![Regions with a value per year, by indicator, 2000-2024](figures/coverage_by_year.png)

GDP per head is complete for every region from 2014; before that Belgium (2000-2002), Romania (2002-2011) and Mayotte (2000-2013) are missing. Population has the same gaps as GDP per head except Belgium. Employment covers 197 regions in every year; youth unemployment only 120, and from 2020 about 200 regions a year. Full coverage tables for every indicator are in `3_report_data_cleaning/evidence/coverage/`.

## 5. Validation

All 10 checks on the real data passed. They were run on the actual files, not assumed; the evidence files are in `3_report_data_cleaning/evidence/`.

| # | Check | Result |
| --- | --- | --- |
| 1 | Every download is a complete Eurostat CSV (header and columns present) | Passed for all 8 files |
| 2 | Row counts match Eurostat's own catalogue | 7 of 7 comparable datasets match exactly (e.g. GDP 75,931 = 75,931); the population table was requested for total age only, so it has no catalogue figure to compare |
| 3 | Downloads agree across two download routes | All 8 files have exactly the same size in bytes from the in-browser fetch and from the direct links |
| 4 | No duplicate region-year values after filtering | 0 duplicates; enforced by the pipeline, which stops otherwise |
| 5 | No unreadable values | 0 values that are not numbers, in all 8 datasets |
| 6 | Region list matches NUTS 2024 | GDP tables hold exactly 244 NUTS2 regions, the official NUTS 2024 count |
| 7 | Values match Eurostat's published figures | 4 regions checked against Eurostat's 2024 news release; differences fit later revisions (e.g. Mayotte 27% now vs 30% then) |
| 8 | The two youth unemployment tables agree | 5,354 of 5,354 overlapping values identical |
| 9 | Real growth from the index agrees with Eurostat's yearly growth | Largest difference over 2000-2024 is 0.42% (log points) in any region |
| 10 | Sector job shares add up | The 4 sectors sum to total employment within 0.12% in every region |

**Automated tests.** 48 unit tests check the code itself on small made-up tables (never real data): codes stay text, missing values are never turned into zero, filters that match nothing stop the run, raw files cannot be overwritten, and the growth formula is correct.

**Rebuild test.** The cleaned files were deleted and rebuilt from the raw snapshot in a fresh copy of the repository. All four cleaned files came out byte-identical (same SHA-256).

## 6. Decisions taken during cleaning

Ten decisions shaped the cleaned data. All were taken by Het (data preparation owner) on 27 Oct 2026; evidence and alternatives for each are in `docs/decision_log.md`.

| # | Decision | Chosen |
| --- | --- | --- |
| D1 | Region population | The 244 NUTS2 regions of today's EU-27, in every year |
| D2 | Study window and source | 2000-2024, Eurostat only (no ARDECO estimates) |
| D3 | Income measure | GDP per head in PPS; euro as a check |
| D4 | Region codes | NUTS 2024 only; labour values under old codes left out |
| D5 | Missing values | Never estimated or set to zero |
| D6 | Quality flags | Kept next to every value; exclusion left to the methods owner |
| D7 | Youth unemployment | `yth_empl_110`, ages 15-29 |
| D8 | Growth measure | Real GDP per head growth from the real GDP index and population |
| D9 | Gapped regions | Kept; a separate region set per test, marked by flag columns |
| D10 | Sector structure | Job shares in 4 broad sectors, measured in 2000 |

## 7. Reproducibility

Anyone with Python 3.11 or newer can rebuild the cleaned data from the raw files in four commands, and will get exactly the same files.

```bash
pip install -r requirements.txt
pip install -e .
python -m pytest
python -m euconv core --snapshot 20261022T122700Z
```

The last command writes the four cleaned files to `2_cleaned_data/`. To also regenerate the evidence for this report, run `python -m euconv schema` and `python -m euconv coverage` with the same `--snapshot` option.

**Same code vs same numbers.** Eurostat revises past figures. Rebuilding from the stored snapshot reproduces the numbers in these reports exactly. A fresh download (`python -m euconv acquire`) uses the same code on Eurostat's latest figures, which may differ slightly; the snapshot date tells readers which version our results rest on.

**Where things are in the repository:**

| Folder | Content |
| --- | --- |
| `1_raw_data/` | Original Eurostat downloads, checksums, English code labels |
| `2_cleaned_data/` | The four cleaned files |
| `3_report_data_cleaning/` | This report and its evidence (schema profiles, coverage tables, row counts) |
| `4_report_data_for_research_questions/` | Report 2 |
| `config/`, `src/`, `scripts/`, `tests/` | The pipeline code and its settings |
| `docs/` | Decision log, data dictionary, AI-use log |

## Sources

- [Eurostat dissemination API (SDMX 2.1)](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction): source of all datasets and code labels
- [Eurostat NUTS classification](https://ec.europa.eu/eurostat/web/nuts): NUTS 2024 with 244 NUTS2 regions
- [Eurostat news, regional GDP per capita 2022](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20240220-2): figures used for the spot check
- [EUR-Lex, Implementing Regulation (EU) 2024/1961](https://eur-lex.europa.eu/eli/reg/2024/1961/oj): regional accounts required from 2000
