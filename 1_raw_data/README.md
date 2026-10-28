# 1. Raw data

The original Eurostat downloads used by the project, stored exactly as received. Do not edit these files;
the pipeline reads them and writes everything else to other folders.

Snapshot: `20261022T122700Z` (downloaded 22 Oct 2026, 12:27 UTC).

| Folder | Eurostat dataset | Content | Rows |
| --- | --- | --- | --- |
| `nama_10r_2gdp/` | GDP at current market prices by NUTS 2 region | 7 units: totals and per head, euro and PPS, % of EU | 75,931 |
| `nama_10r_2gvagr/` | GDP and GVA in volume by NUTS 2 region | % change on previous year, index 2020 = 100 | 39,980 |
| `nama_10r_3popgdp/` | Average annual population to calculate regional GDP | thousand persons | 42,409 |
| `demo_r_d2jan/` | Population on 1 January by age, sex and NUTS 2 region | total age only, by sex | 47,422 |
| `lfst_r_lfe2emprt/` | Employment rates by sex, age and NUTS 2 region | % | 436,176 |
| `lfst_r_lfu3rt/` | Unemployment rates by education level, sex, age and NUTS 2 region | % | 1,665,850 |
| `yth_empl_110/` | Youth unemployment rate by sex, age and NUTS 2 region | % | 218,088 |
| `nama_10r_3empers/` | Employment by sector (NACE), NUTS 3 and higher | thousand persons | 1,485,959 |

Each `data.csv.gz` is a compressed CSV in Eurostat's SDMX-CSV format: one row per value, with columns
`DATAFLOW, LAST UPDATE, freq, <dimensions...>, geo, TIME_PERIOD, OBS_VALUE, OBS_FLAG, CONF_STATUS`.
The files contain all countries, regions at every level, EU totals and non-EU regions; the cleaned data in
`2_cleaned_data/` holds the relevant selection.

## Other files

* `manifest.json`: for every file, the exact Eurostat download address, download time, size in bytes and
  SHA-256 checksum. This proves which data the project used.
* `labels.json`: English names for the codes (regions, units, ages, sectors, flags), from Eurostat's code lists.

## Opening a file

* Python: `pd.read_csv("1_raw_data/20261022T122700Z/nama_10r_2gdp/data.csv.gz", dtype=str)` reads it directly.
* Excel: unzip the `.gz` file first (for example with 7-Zip), then open the CSV. The two largest files have more
  than 1 million rows and do not fit in one Excel sheet.

## Downloading again

`python -m euconv acquire` downloads a fresh copy into a new dated folder (an existing snapshot is never
overwritten). Eurostat revises past figures, so a new download may differ slightly from this snapshot.
