# 6. Analysis (first pass)

First-pass convergence analysis on the cleaned data: one section per research question, then the models and their checks (section 8). Working results for
the team to check, discuss and refine; the final methods and interpretation are team decisions.

| File | Content |
| --- | --- |
| `analysis.ipynb` | The notebook, with every result and chart already shown. Open on GitHub to read it without running |
| `figures/` | The charts as PNG files (ready for slides and the report) |
| `results/` | Every results table as CSV |

To run it: open from this folder (or the main folder) and choose *Run All*. Needs pandas, numpy, matplotlib,
statsmodels, scipy and scikit-learn (`pip install -r requirements.txt` from the main folder).

## Main findings (first pass)

| Question | Finding |
| --- | --- |
| RQ1 Dispersion | The spread of GDP per head between regions fell by about a quarter (0.46 to 0.34), with a pause in 2009-2013 |
| RQ2 Catch-up | Poorer regions grew faster: beta = -1.53 (95% CI -2.01 to -1.04); every robustness check is negative |
| RQ3 Groups | Catch-up comes from regions of countries that joined in 2004 or later; among older members the gap widened (euro crisis) |
| RQ4 Disagreement | All of the convergence is between countries; gaps inside countries did not shrink (within-country beta about 0) |
| RQ5 Exceptions | Capital regions of newer members and Ireland grew far faster than expected; Greek regions, Ceuta, Melilla and Guyane far slower |

## Models (section 8)

| Model | Result |
| --- | --- |
| 8.1 Diagnostics of the beta regression | Errors unequally spread (Breusch-Pagan p = 0.001), so country-clustered errors are used; without the 11 most influential regions beta is -1.59, almost unchanged |
| 8.2 Conditional beta (multiple regression) | Holding 2000 structure and employment equal, catch-up is stronger (beta -2.14, R2 0.60) |
| 8.3 Beta and sigma by sub-period | Strong catch-up 2000-2008 (-2.30), none in the 2008-2013 crisis (-0.60, not significant), back after 2013 (-1.54) |
| 8.4 Other spread measures, population weighting | All fall 2000-2024: sd of log -26%, Theil -28%, population-weighted -31%, coefficient of variation -10% |
| 8.5 k-means clustering on regional paths | 3 stable groups (bootstrap agreement 0.86): catching up (east), boom-crisis-partial recovery (south), rich core slowly losing ground |
| 8.6 Leave-one-country-out cross-validation | Starting income cuts prediction error for unseen countries by 17% against a simple average; structure adds almost nothing out of sample |

**Data warning:** Romania's regional real growth figures do not fit its own nominal figures (section 7 of the
notebook). Results are shown with and without Romania; the conclusions do not change.
