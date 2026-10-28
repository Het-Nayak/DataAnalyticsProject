# 5. Code: data cleaning

The complete data cleaning code, from the raw Eurostat files in `1_raw_data/` to the cleaned files in
`2_cleaned_data/`. Two versions with exactly the same code:

| File | What it is | How to run |
| --- | --- | --- |
| `data_cleaning.ipynb` | Jupyter notebook: each step explained, with its output already shown (tables, counts, checks) | Open in Jupyter or VS Code and choose *Run All* |
| `data_cleaning.py` | The same code as one plain Python script | `python 5_code_data_cleaning/data_cleaning.py` from the main folder |

Requirements: Python 3.9 or newer and pandas (`pip install pandas`).

## Steps

1. Check the raw files are the original downloads (SHA-256 checksums from `manifest.json`)
2. Read the raw files safely (every column as text, no automatic conversion)
3. Keep only EU-27 NUTS2 regions (drop countries, NUTS1, NUTS3, EU totals, non-EU regions, extra-regio and not-regionalised codes)
4. Fix the region list: the 244 NUTS 2024 regions of the GDP table
5. Select one measure per indicator, check one value per region and year, keep 2000-2024, convert values to numbers
6. Build the long table and the wide panel (244 regions x 25 years)
7. Build the region summary: start and end levels, real growth per head, income group, sector shares, test flags
8. Save the four cleaned files
9. Quality checks (the run stops with an error if any check fails)

Running either version reproduces the files in `2_cleaned_data/` exactly (same bytes). To write the output
elsewhere, use `--out <folder>` with the script, or change `OUT_DIR` in the notebook's settings cell.

The reasons for each choice are in [`docs/decision_log.md`](../docs/decision_log.md) and in
[Report 1](../3_report_data_cleaning/REPORT_1_DATA_CLEANING.md).
The modular pipeline in `src/euconv/` (with 48 automated tests) does the same cleaning and also produces the
evidence files for Report 1; this folder is the single-file version for reading and submission.
