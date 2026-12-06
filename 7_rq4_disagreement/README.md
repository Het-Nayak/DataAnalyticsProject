# 7. RQ4: Where do convergence measures disagree, and why?

Modeling for research question 4 (Het Nayak). Open `rq4_disagreement.ipynb` on GitHub to read it with every
result and chart shown, or run it (pandas, numpy, scipy, statsmodels, matplotlib).

All models use the same 224 regions with complete GDP per head 2000-2024, so disagreements between measures
cannot come from different samples.

## Models

| # | Model | Finding |
| --- | --- | --- |
| 1 | Disagreement map: 8 spread measures and 2 betas over 4 periods | All agree on convergence 2000-2024; they split in the 2008-2013 crisis (headline -2%, coefficient of variation, Theil and euro +3%, beta not significant) |
| 2 | Sigma-beta decomposition (exact): change in the gap = catch-up effect + shock effect | Shocks cancelled 30% of catch-up over 2000-2024 and 67% in the crisis; in 2011, 2012 and 2020 the gap rose while catch-up stalled |
| 3 | Quantile model of the distribution | Bottom caught up (P50/P10 -33%), upper half unchanged, very top pulled away (P99/P50 +24%): level-based measures show less convergence |
| 4 | Rank mobility | Little leapfrogging (rank correlation 0.87; 15% of region pairs swapped order) |
| 5 | Markov transition model | Long-run distribution has one central group; no poverty club |
| 6 | Levels model: between vs within countries, capital effect | Catch-up between countries (beta -2.07); none within (-0.08) because capitals grow 0.5 points a year faster; without capitals, regions inside countries converge (-0.43) |

## Answer to RQ4

The measures agree that regional disparities fell between 2000 and 2024. They disagree:
- during the 2008-2013 crisis, because region-specific shocks offset most of the catch-up;
- on how much the gap fell, because the bottom caught up while the very top pulled away;
- between levels, because capital regions pull ahead inside their countries while countries converge.

Sigma (standard deviation of log GDP per head in PPS) answers the research question about disparities. Beta
explains how the gap closed.

## Files

| Folder | Content |
| --- | --- |
| `figures/` | The six charts as PNG |
| `results/` | Every results table as CSV |
