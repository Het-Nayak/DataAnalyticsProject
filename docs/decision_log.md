# Decision log

Every decision that could change the convergence conclusion is recorded here.
Status: **proposed** (recommendation, not agreed), **confirmed** (agreed by the team, with date),
**unresolved** (open question). Only confirmed decisions may be described as decisions in the report.

---

## D1 Geographic population

| Field | Entry |
| --- | --- |
| Issue | Which regions are compared across the whole period |
| Evidence | Membership changed in 2004, 2007, 2013 and 2020; a changing population changes dispersion mechanically |
| Alternatives | (a) fixed EU-27 (post-2020 membership) for all years; (b) membership year by year; (c) EU-27 plus EFTA |
| Proposed | (a) fixed EU-27, applied through `project.countries` in the config |
| Reasoning | A trend in dispersion is only interpretable if the same regions are compared each year |
| Expected effect | Pre-accession years of newer members are included; must be stated as a limitation |
| Validation | Coverage stage shows which of these regions have data in early years |
| Selected | (a) fixed EU-27: the 244 NUTS2 regions of the GDP table, in every year |
| Status | confirmed 2026-10-27 (Het) |

## D2 Study window and data source

| Field | Entry |
| --- | --- |
| Issue | The brief mentions about 30 years; official NUTS2 accounts may start around 2000 for many countries |
| Evidence | Implementing Regulation (EU) 2024/1961 sets 2000 as the required start for regional accounts back-casting; ARDECO (JRC) extends most series to 1980 but includes estimates |
| Alternatives | (a) Eurostat only, window set by coverage; (b) ARDECO for the long run, Eurostat as a check; (c) both, reported side by side |
| Proposed | Decide after the coverage matrix is available; leaning (a) for the headline with (b) as robustness if the team wants the long window |
| Validation | `coverage/gdp_pps_per_head_summary.json`: first year with full regional coverage, by country |
| Evidence (snapshot 20261022T122700Z) | Eurostat NUTS2 GDP covers 2000-2024 only. 224 of 244 regions complete; gaps: Belgium 2000-2002, Romania 2002-2011, Mayotte 2000-2013. Real growth complete 2001-2024 for all 244 |
| Selected | 2000-2024, Eurostat only. ARDECO not used: its early values include JRC estimates |
| Status | confirmed 2026-10-27 (Het, data preparation owner) |

## D3 GDP measure per test

| Field | Entry |
| --- | --- |
| Issue | Nominal EUR, PPS and volume measures answer different questions |
| Evidence | nama_10r_2gdp is at current market prices (EUR and PPS per inhabitant, and indices to the EU-27 average) |
| Alternatives | PPS per head for both tests; PPS for sigma and volume growth for beta; EUR as a robustness check |
| Proposed | Sigma: log PPS per head (cross-country price levels removed each year). Beta: real growth from a volume series; initial level in PPS |
| Owner | Methods owner decides; data layer delivers all candidates |
| Selected | Headline income level: GDP per head in PPS; EUR kept as robustness check. Growth: see D8 |
| Status | confirmed 2026-10-27 (Het); methods owner informed |

## D4 NUTS reference version

| Field | Entry |
| --- | --- |
| Issue | Codes and boundaries change with each NUTS revision; NUTS 2027 applies from 1 Jan 2027 |
| Evidence | Eurostat NUTS pages: NUTS 2024 has 244 NUTS2 regions, NUTS 2027 has 242 |
| Alternatives | Freeze NUTS 2024; use whatever version each dataset is published in; aggregate problem regions to NUTS1 |
| Proposed | Freeze NUTS 2024; map only with official correspondence tables; log every unmapped code |
| Validation | Coverage stage lists codes seen only in some years and compares data codes with the reference list |
| Evidence (snapshot 20261022T122700Z) | GDP, GDP volume, population-for-GDP and sector employment: exactly 244 NUTS 2024 codes. LFS tables and demo_r_d2jan also contain older codes (HR04, HU10, IE01, IE02, LT00, NL31, NL33, PT16-PT18, SI01, SI02; EL11-EL25 in population) |
| Selected | Freeze NUTS 2024 (the 244 regions of the GDP table). Values under old codes in labour tables are left out, not mapped: some changes are boundary redraws that cannot be converted without NUTS3 data |
| Expected effect | Employment and youth unemployment lose early years in HR, HU, IE, LT, NL, PT, SI; GDP, growth and population unaffected |
| Status | confirmed 2026-10-27 (Het) |

## D5 Missing values and imputation

| Field | Entry |
| --- | --- |
| Issue | Gaps cluster in early years and some countries |
| Rule in code | Missing stays missing; nothing is zero-filled; unparseable values are counted and reported |
| Selected | No imputation anywhere. Gaps handled by region sets per test (D9) |
| Status | confirmed 2026-10-27 (Het) |

## D6 Status flags

| Field | Entry |
| --- | --- |
| Issue | Eurostat marks values as provisional, estimated, break in series, low reliability, etc. |
| Rule in code | Flags are kept with every value and summarised in coverage outputs |
| Selected | Flags kept in core_panel_long.csv with English labels; exclusion of flagged values left to the methods owner as a robustness check |
| Status | confirmed 2026-10-27 (Het) |

## D7 Youth unemployment source

| Field | Entry |
| --- | --- |
| Issue | Two candidate tables (lfst_r_lfu3rt and yth_empl_110) |
| Evidence | Total rows of lfst_r_lfu3rt equal yth_empl_110 exactly (5,354 of 5,354 values for 15-24). In 2000-2024 for the 244 regions, age 15-29 has 5,240 values and 120 complete regions vs 4,834 and 88 for 15-24 |
| Selected | yth_empl_110, age 15-29, total sex, unit % of labour force aged 15-29 |
| Status | confirmed 2026-10-27 (Het) |

## D8 Growth measure for the catch-up test

| Field | Entry |
| --- | --- |
| Issue | Convergence concerns income per person; total GDP growth also reflects population change |
| Evidence | Real GDP volume index (2020 = 100) complete for all 244 regions 2000-2024; population for GDP per head available for 243 regions in 2000 (not Mayotte) |
| Selected | Real GDP per head growth, average log growth in % per year: (ln(index end/start) - ln(population end/start)) / years x 100. Start and end years only |
| Validation | Total real growth from the index matches chained yearly % growth to within 0.42% (log points) over 2000-2024 for every region |
| Status | confirmed 2026-10-27 (Het); methods owner informed |

## D9 Region sets per test

| Field | Entry |
| --- | --- |
| Issue | GDP per head gaps: Belgium 2000-2002, Romania 2002-2011, Mayotte 2000-2013. A changing set of regions distorts dispersion |
| Selected | Sigma headline: 224 regions with all 25 years (flag in_sigma_balanced_2000_2024). Sigma check: 243 regions 2012-2024 (in_sigma_full_2012_2024). Beta headline: base 2000, 232 regions, includes Romania (in_beta_base_2000). Beta check: base 2003, 235 regions, includes Belgium, excludes Romania (in_beta_base_2003) |
| Reasoning | No imputation; every region kept in at least one test; Romania, a key catch-up case, stays in the headline beta test |
| Status | confirmed 2026-10-27 (Het); methods owner informed |

## D10 Sector structure for grouping

| Field | Entry |
| --- | --- |
| Issue | Grouping by economic structure (RQ3) needs sector data; using later years would mix outcome into the groups |
| Selected | Job shares in 2000 from nama_10r_3empers: agriculture (A), industry (B-E), construction (F), services (G-I, J, K-N, O-U). Shares of the sum of these groups |
| Validation | The groups add up to total employment within 0.12% for every region in 2000; 232 regions covered (Belgium and Mayotte missing in 2000) |
| Status | confirmed 2026-10-27 (Het) |
