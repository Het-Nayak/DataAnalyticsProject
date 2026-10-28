# Are EU Regions Converging? (Project C)

Data Analytics module, Constructor University. This repository holds the data for the team project and the
pipeline that prepared it. Every value comes from Eurostat and can be traced back to the original download.

## What is in this repository

| Folder | What it holds | Start with |
| --- | --- | --- |
| [`1_raw_data/`](1_raw_data/) | The original Eurostat downloads (8 datasets), unchanged, with checksums | [README](1_raw_data/README.md) |
| [`2_cleaned_data/`](2_cleaned_data/) | The analysis-ready data: 244 EU regions x 2000-2024 | [README](2_cleaned_data/README.md) |
| [`3_report_data_cleaning/`](3_report_data_cleaning/) | **Report 1:** how the data was cleaned and checked, with the evidence files | [Report 1](3_report_data_cleaning/REPORT_1_DATA_CLEANING.md) |
| [`4_report_data_for_research_questions/`](4_report_data_for_research_questions/) | **Report 2:** which data matters for our research questions and how to use it | [Report 2](4_report_data_for_research_questions/REPORT_2_DATA_FOR_RESEARCH_QUESTIONS.md) |
| [`5_code_data_cleaning/`](5_code_data_cleaning/) | **The data cleaning code** as one notebook and one script: raw data in, cleaned data out | [Notebook](5_code_data_cleaning/data_cleaning.ipynb) |
| `config/`, `src/`, `scripts/`, `tests/` | The full data preparation pipeline (Python), with tests and evidence files | this README, below |
| `docs/` | Decision log, data dictionary, AI-use log | [Decision log](docs/decision_log.md) |

**Team members analysing the data:** read Report 2, then use the two files `2_cleaned_data/core_panel_wide.csv`
and `2_cleaned_data/region_summary.csv`.

## The data in one minute

* 244 EU regions (NUTS2, 2024 boundaries), years 2000-2024, 8 indicators per region and year.
* Income: GDP per head in PPS. Growth: real GDP per head growth, ready in `region_summary.csv`.
* Nothing estimated: an empty cell means Eurostat has no value.
* Gaps in GDP per head (Belgium 2000-2002, Romania 2002-2011, Mayotte 2000-2013) are handled with flag columns
  that say which regions to use in each test.

## Rebuild the cleaned data

Quickest way: run the notebook `5_code_data_cleaning/data_cleaning.ipynb`, or
`python 5_code_data_cleaning/data_cleaning.py` (needs only pandas).

Full pipeline with tests and evidence files (requires Python 3.11 or newer):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m pytest                                          # 48 tests
python -m euconv schema   --snapshot 20261022T122700Z     # evidence: dataset profiles
python -m euconv coverage --snapshot 20261022T122700Z     # evidence: coverage tables
python -m euconv core     --snapshot 20261022T122700Z     # the cleaned files in 2_cleaned_data/
```

Rebuilding from the stored snapshot reproduces the cleaned files exactly. `python -m euconv acquire` downloads
Eurostat's latest figures into a new snapshot; these may be revised compared with the one used here.

## Source

Eurostat regional statistics, dissemination API (SDMX 2.1), downloaded 22 Oct 2026.
Eurostat data may be reused with acknowledgement of the source.
