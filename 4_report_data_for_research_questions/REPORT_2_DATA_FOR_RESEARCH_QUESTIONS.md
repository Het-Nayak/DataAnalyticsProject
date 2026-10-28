# Report 2: The Data That Matters for Our Research Questions

28 Oct 2026 · Prepared by Het (Data Preparation and Reproducibility) · [Shared online version](https://claude.ai/artifact/1Fi9cPPnDNVbfjSwSqZihV)

## Summary

Our question is whether EU regions are converging. Three things answer it, and all three are in the two files in `2_cleaned_data/`.

| What the answer needs | Variable | File |
| --- | --- | --- |
| How rich a region is (income level) | `gdp_pps_per_head` | `core_panel_wide.csv` (every year) and `region_summary.csv` (2000, 2003, 2024) |
| How fast it grew | `real_gdp_per_head_growth_2000_2024_pct_per_year` | `region_summary.csv` |
| Which regions to compare | the four `in_...` flag columns | `region_summary.csv` |

Everything else supports the story: the income index and income group help describe regions, population allows weighting, and employment, youth unemployment and sector shares help explain why some regions differ from the pattern.

The data covers 244 EU regions from 2000 to 2024. It can show whether gaps between regions narrowed and whether poorer regions grew faster. It cannot show why, and in particular it cannot prove that EU cohesion funding caused any change.

## 1. What convergence means in this data

The project brief asks: are EU regions converging economically over time, or are disparities persisting or widening? Economists test this in two ways, and our data is prepared for both.

**Sigma-convergence: is the spread between regions shrinking?** For each year, measure how far regions' incomes are apart. If the spread falls over time, regions are converging.

```latex
\sigma_t = \text{standard deviation across regions of } \ln(\text{gdp\_pps\_per\_head}_{i,t})
```

- Column: `gdp_pps_per_head` in `core_panel_wide.csv`, one value per region and year.
- Why the log: it measures relative gaps. A region at 20,000 PPS and one at 40,000 PPS are as far apart as 10,000 and 20,000.
- Regions: the same 224 regions every year (`in_sigma_balanced_2000_2024 = 1`).

**Beta-convergence: do poorer regions grow faster?** Compare each region's starting income with its growth afterwards. If poorer regions grew faster on average, the line slopes downward (a negative beta).

```latex
g_i = \alpha + \beta \ln(\text{gdp\_pps\_per\_head\_2000}_i) + \varepsilon_i
```

- Growth `g`: `real_gdp_per_head_growth_2000_2024_pct_per_year` in `region_summary.csv`.
- Starting income: `gdp_pps_per_head_2000` in `region_summary.csv`.
- Regions: `in_beta_base_2000 = 1` (232 regions).

**The two can disagree.** Poorer regions can grow faster on average while the overall spread stays the same, for example if some regions overtake others or shocks hit some regions only. That is why the project brief asks for both tests (RQ4).

## 2. Research question by research question

Each research question needs only a few columns. The table lists, for each one, what to use and the main caution.

| Research question | What it asks | Main variables | File and regions | Main caution |
| --- | --- | --- | --- | --- |
| **RQ1 Dispersion** | Is the spread between regions narrowing or widening? | `gdp_pps_per_head` (log), each year | `core_panel_wide.csv`; headline `in_sigma_balanced_2000_2024` (224), check `in_sigma_full_2012_2024` (243) | Never let the set of regions change between years |
| **RQ2 Catch-up** | Do initially poorer regions grow faster? | `gdp_pps_per_head_2000` (log) and `real_gdp_per_head_growth_2000_2024_pct_per_year` | `region_summary.csv`; headline `in_beta_base_2000` (232), check `in_beta_base_2003` (235) with the 2003 columns | An average relationship; individual regions can behave differently |
| **RQ3 Groups** | Which groups of regions follow similar paths? | `income_group_2000`, `country`, the four `share_..._2000_pct` columns, `employment_rate_20_64`, `youth_unemployment_15_29` | `region_summary.csv` for start-year groups; `core_panel_wide.csv` for labour data over time | Define groups with start-year (2000) values only, so groups are not built from the outcome |
| **RQ4 Disagreement** | Where do sigma and beta disagree, and why? | Results of RQ1 and RQ2; `gdp_eur_per_head` as a check | Both files | Compare like with like: same years and, where possible, same regions |
| **RQ5 Exceptions** | Which regions break the pattern? | Residuals from the RQ2 test; `gdp_pps_index_eu100_2000` and `_2024`; labour and sector variables to describe them | `region_summary.csv`, then `core_panel_wide.csv` for their history | Check data reasons first: commuting regions, flagged values, Romania's gap |

**Starting groups in 2000** (from `income_group_2000`, using the EU's cohesion policy thresholds):

| Income group in 2000 | Regions |
| --- | --- |
| Below 75% of EU average | 73 |
| 75-100% of EU average | 50 |
| Above 100% of EU average | 109 |
| No 2000 value (Belgium, Mayotte) | 12 |

## 3. The key variables in plain words

Five variables carry the analysis. The example values are for Burgenland in Austria (AT11), taken from the cleaned files.

| Variable | Plain meaning | Example: Burgenland |
| --- | --- | --- |
| `gdp_pps_per_head` | Economic output per resident, adjusted so that one unit buys about the same in every country (purchasing power standard, PPS) | 16,200 PPS in 2000; 34,400 PPS in 2024 |
| `gdp_pps_index_eu100` | The same, as a percentage of the EU average that year (EU = 100) | 88 in 2000; 86 in 2024 |
| `real_gdp_per_head_growth_2000_2024_pct_per_year` | Average yearly growth of real output per person, after removing inflation and population change | 1.00% per year |
| `population_thousand` | Residents (average over the year), in thousands | 276 in 2000; 302 in 2024 |
| `in_..._` flags | 1 = use this region in that test, 0 = leave it out | 1 in all four tests |

**Why PPS rises much faster than real growth.** Burgenland's PPS value more than doubled, yet real growth was only 1% a year. PPS is in current prices, so it includes inflation. Use PPS to compare regions within a year, and real growth to measure change over time.

**Why the index can fall while the region grows.** Burgenland grew in real terms, yet its index slipped from 88 to 86: its position relative to the EU average fell slightly while its own output rose. The index shows relative position, not growth.

**Supporting variables:** `employment_rate_20_64` (share of people aged 20-64 in work), `youth_unemployment_15_29` (share of the labour force aged 15-29 that is unemployed, not of all young people), and the sector shares in 2000 (share of jobs in agriculture, industry, construction and services). Definitions of every column are in [2_cleaned_data/README.md](../2_cleaned_data/README.md).

## 4. Which regions to use for which test

Some regions have gaps in GDP per head, so each test uses the regions that have complete data for it. Filter the flag column to 1; no gaps were filled with estimates.

| Test | Flag column | Regions | Left out |
| --- | --- | --- | --- |
| Sigma, headline (2000-2024) | `in_sigma_balanced_2000_2024` | 224 | Belgium (11), Romania (8), Mayotte |
| Sigma, check (2012-2024) | `in_sigma_full_2012_2024` | 243 | Mayotte |
| Beta, headline (start 2000) | `in_beta_base_2000` | 232 | Belgium (11), Mayotte |
| Beta, check (start 2003) | `in_beta_base_2003` | 235 | Romania (8), Mayotte |

**Why this matters for the answer.** Romania's regions started at 18% to 58% of the EU average in 2000 and include the fastest-growing region in the EU (Bucuresti-Ilfov, 8.1% per person per year). They are in the headline catch-up test. In the headline spread test they are missing, so the 2012-2024 check with all regions shows whether that matters. If headline and check results agree, the conclusion does not depend on the gaps.

## 5. Data that matters less, and data not to use

Not every column deserves equal weight. Using the wrong one for a test is the most likely way to reach a wrong conclusion.

| Data | Status | Why |
| --- | --- | --- |
| `gdp_eur_per_head` | Check only | Euro values include price-level differences between countries; poorer countries look poorer than they are. Use it only to show how much prices matter (RQ4) |
| `real_gdp_growth_pct` (yearly) | Background only | Total GDP growth for one year, not per person. Use the per-person growth in the region summary for the catch-up test |
| `real_gdp_index_2020` | Input only | Used to compute real growth per head; rarely needed on its own |
| `employment_rate_20_64`, `youth_unemployment_15_29` | Supporting | Fewer regions with full data, breaks in series and low-reliability values. Good for describing groups and exceptions, not for the headline test |
| Change in `gdp_pps_per_head` over time | Do not use as growth | Mixes real growth with inflation |
| Raw files in `1_raw_data/` | Do not analyse directly | They contain other regions, levels, units and breakdowns; the cleaned files already hold the right selection |
| Values flagged `u` (low reliability) | Use with care | Consider a robustness check without them (flags are in `core_panel_long.csv`) |

## 6. Pitfalls when interpreting the results

The numbers are reliable; the risks lie in what is read into them. These points belong in the limitations section of the final report.

- **Convergence is not proof that EU funding worked.** The data shows patterns. Claiming that cohesion policy caused them would need a separate causal design.
- **A negative beta is an average.** It does not mean every poor region caught up. Look at the exceptions (RQ5).
- **Commuting inflates some regions.** GDP is counted where people work, population where they live. Capital regions such as Brussels, Prague or Luxembourg look richer than their residents are. Some Irish regions are inflated by multinational company profits. Check whether results hold without them.
- **Growth figures are partly estimated.** 80% of regional real growth values carry Eurostat's estimated flag.
- **25 years, not 30.** Official regional GDP starts in 2000; say so rather than implying a longer period.
- **Same regions, including before EU entry.** Regions of countries that joined in 2004, 2007 and 2013 are included from 2000. This keeps comparisons consistent but should be stated.
- **Breaks in labour data.** A jump in employment or youth unemployment in a year flagged `b` may come from a survey change, not a real change.

## 7. Quick start in Python

This code loads the two files and prepares the inputs for both tests. It was run on the real files: it selects 224 regions for sigma and 232 for beta, with no missing values in either. It shows how to select the data; choosing the final model and reading the results is the methods work.

```python
import numpy as np
import pandas as pd

panel = pd.read_csv("2_cleaned_data/core_panel_wide.csv", dtype={"geo": str})
summary = pd.read_csv("2_cleaned_data/region_summary.csv", dtype={"geo": str})

# RQ1 sigma: same 224 regions every year
keep = summary.loc[summary["in_sigma_balanced_2000_2024"] == 1, "geo"]
p = panel[panel["geo"].isin(keep)]
sigma = p.groupby("year")["gdp_pps_per_head"].apply(lambda x: np.log(x).std(ddof=0))

# RQ2 beta: 232 regions, start income 2000, growth 2000-2024
b = summary[summary["in_beta_base_2000"] == 1]
x = np.log(b["gdp_pps_per_head_2000"])
y = b["real_gdp_per_head_growth_2000_2024_pct_per_year"]
beta, alpha = np.polyfit(x, y, 1)   # a negative beta means poorer regions grew faster
```

In Excel: open `region_summary.csv`, filter `in_beta_base_2000` to 1, and plot `gdp_pps_per_head_2000` (horizontal axis, log scale) against `real_gdp_per_head_growth_2000_2024_pct_per_year`.

## Sources

- [Report 1: Data Cleaning Report](../3_report_data_cleaning/REPORT_1_DATA_CLEANING.md), for how the data was prepared and checked
- [Eurostat regional statistics, dissemination API](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-introduction): source of all data (snapshot 22 Oct 2026)
- [Eurostat NUTS classification](https://ec.europa.eu/eurostat/web/nuts): the 244 NUTS2 regions of NUTS 2024
- [Eurostat news, regional GDP per capita](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20240220-2): commuting and multinational effects on regional GDP per head
