# Are EU regions converging? (Project C)

Data Analytics module, Constructor University, Team 5: Yashwanth Srinivasa Kumar, Mihle Mabhengu, Kagiso Thatayaone Makgwa, Ofentse Motlhatswi and Het Pankajbhai Nayak. Lecturer: Dr Mariia Snigireva.

This repository holds the data and the code behind our report on income and employment convergence in 244 EU regions from 2000 to 2024. All the code is in one notebook, [`Project_C_Code.ipynb`](Project_C_Code.ipynb). It starts from the raw Eurostat files stored here and produces every table, figure and number in the report. Its last cell compares the 127 numbers quoted in the report with the values the code computes, and the run stops with an error if any of them disagree.

## What you need

* Python 3.11. We used 3.11.9; newer 3.11 releases should also work.
* An internet connection to install the Python packages. The Eurostat data is already in the repository, so the code does not download anything.
* About two minutes. The whole notebook runs in well under a minute on a normal laptop; installing the packages takes longer.

## Run the code from scratch

1. Get the repository, either with `git clone https://github.com/Het-Nayak/DataAnalyticsProject.git` or with the green **Code** button and **Download ZIP** (unzip it afterwards).
2. Open a terminal in the main folder of the repository, the one that contains `Project_C_Code.ipynb`.
3. Create a clean Python environment and install the exact package versions we used.

   Windows (Command Prompt or PowerShell):

   ```
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```

   macOS or Linux:

   ```
   python3.11 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

4. Run the notebook from top to bottom:

   ```
   jupyter nbconvert --to notebook --execute Project_C_Code.ipynb --output Project_C_Code_run.ipynb
   ```

   This writes a new copy, `Project_C_Code_run.ipynb`, with all outputs. You can also open `Project_C_Code.ipynb` in VS Code or Jupyter, choose the `.venv` environment as the kernel and use *Restart and Run All*.

5. Check the last cell. It should print `All 127 numbers quoted in the report match the code.`

The run rebuilds the cleaned data in `2_cleaned_data/` (the files come out byte for byte the same as the ones in the repository) and writes the figures and result tables to `outputs/`.

## What the notebook does

| Part | What it does | Report section |
| --- | --- | --- |
| 1 | Turns the raw Eurostat files into the cleaned panel and the region summary, with checks that stop the run if the data looks wrong | Data preparation and reproducibility |
| 2 | Question 1 (spread of income and employment over time), Question 2 (catch-up regressions, Models 1 to 3), Question 3 (K-Means and Ward clustering), Question 4 (comparison of the two tests) | Method choice and execution; Interpretation of results |
| 3 | Further models for Question 4: eight spread measures, the split of the change in spread into catch-up and shocks, quantile ratios, rank mobility, a Markov model and the between- and within-country model | Method choice and execution; Interpretation of results |
| 4 | Tests the catch-up models on data they did not see: leave one country out, and train on 2000-2012 then test on 2012-2024, against a baseline with no catch-up | Method choice and execution |
| 5 | Lists where the answer does not hold: countries whose regions moved apart, capital regions, and poorer regions that fell further behind | Interpretation of results |
| 6 | Draws Figures 1 to 6 of the report | All sections |
| 7 | Recomputes every number quoted in the report and checks it against the text | All sections |

## Folders

| Folder | What it holds |
| --- | --- |
| `1_raw_data/20261022T122700Z/` | The eight Eurostat downloads of 22 October 2026, unchanged, with a SHA-256 checksum for each file in `manifest.json`. This is the only input the notebook needs. |
| `2_cleaned_data/` | The cleaned files: the panel of 244 regions by 25 years, the long table with Eurostat's quality flags, the indicator list and the one-row-per-region summary. |
| `outputs/` | Created by the notebook: `figures/` for Figures 1 to 6, `rq4/` for the Question 4 results, plus `heldout_evaluation.csv`, `regions_falling_behind.csv` and `report_numbers_check.csv`. |
| `3_report_data_cleaning/`, `4_report_data_for_research_questions/` | Two short reports on how the data was cleaned and which variables answer which question. |
| `5_code_data_cleaning/` | The data cleaning step on its own, as a notebook and as a plain script. Part 1 of `Project_C_Code.ipynb` contains the same code. |
| `config/`, `src/`, `scripts/`, `tests/` | The original data pipeline with 48 automated tests (see below). |
| `docs/` | Decision log (why each cleaning choice was made), data dictionary and AI-use log. |

## The data

All data comes from Eurostat's regional statistics, through its SDMX 2.1 dissemination API.

| Dataset | What it measures | Used for |
| --- | --- | --- |
| `nama_10r_2gdp` | GDP per head, euro and PPS | Income level |
| `nama_10r_2gvagr` | Real GDP (volume index) | Real growth |
| `nama_10r_3popgdp` | Average population | Growth per person |
| `nama_10r_3empers` | Jobs by sector | Sector shares |
| `lfst_r_lfe2emprt` | Employment rate | Employment |
| `yth_empl_110` | Youth unemployment rate | Supporting data |
| `lfst_r_lfu3rt` | Unemployment by education | Checked, not used |
| `demo_r_d2jan` | Population on 1 January | Checked, not used |

No value was estimated, filled in or set to zero. An empty cell means Eurostat has no value. GDP per head is missing for Belgium (2000-2002), Romania (2002-2011) and Mayotte (2000-2013), so each test uses only the regions that have the data it needs.

Eurostat revises its figures, so a new download may differ slightly from ours. The optional pipeline below can download a new snapshot with `python -m euconv acquire`.

## Optional: the original data pipeline and its tests

```
python -m pip install -e .
python -m pytest
python -m euconv core --snapshot 20261022T122700Z
```

`pytest` runs 48 tests. The last command rebuilds `2_cleaned_data/` with the pipeline instead of the notebook; both give identical files.

## Use of AI

We used Claude (Anthropic) for parts of the work. The report's section "Declaration of AI use" and `docs/ai_use_log.md` say what it was used for and how the results were checked.
