# AI-use log

Required by the instructor. One entry per working session. Record only what is known; do not estimate
token counts or cost unless the tool reports them.

| Date | Tool and model | Task supported | What the human verified | Effort / cost |
| --- | --- | --- | --- | --- |
| 2026-10-19 | Claude (claude.ai), model Claude Opus 5.5 | Project scoping document; candidate Eurostat datasets and NUTS facts from web search; pipeline stages 1-3 (config, acquisition, schema profiling, coverage) and their unit tests | To do: read each module, run tests locally, run the pipeline on real data, check dataset codes in the Eurostat data browser | Not measured |
| 2026-10-22 | Claude (claude.ai), model Claude Opus 5.5 | Fetching the 8 Eurostat datasets via the user's Chrome (AI workspace blocked); snapshot import, schema, coverage and extract stages; code labels; first core panel | Downloads checked against Eurostat catalogue counts (GDP: 75,931 rows); values spot-checked against Eurostat news release | Not measured |
| 2026-10-27 | Claude (claude.ai), model Claude Opus 5.5 | Data inventory; recommendations for decisions D1-D10 (decided by Het); region summary with real growth per head, sector shares and test flags; data report | Growth from index cross-checked against chained yearly growth (max 0.42% difference); sector shares sum to 100%; 48 unit tests pass | Not measured |
| 2026-10-28 | Claude (claude.ai), model Claude Opus 5.5 | Report 1 (data cleaning) and Report 2 (data for the research questions); repository reorganised into raw data, cleaned data and the two reports | Quick-start code run on the real files; clean rebuild in the new layout reproduces the cleaned files identically | Not measured |
| 2026-10-28 | Claude (claude.ai), model Claude Opus 5.5 | Single-file data cleaning code for submission: `5_code_data_cleaning/data_cleaning.ipynb` and `data_cleaning.py` (same code as the pipeline, in one file) | Notebook executed end to end; both versions reproduce the four cleaned files byte for byte; 13 quality checks pass | Not measured |

## Notes for this entry

* Prompt: the team's master project prompt for Project C, followed by "Python".
* 19 Oct: the AI workspace could not reach Eurostat (network policy). From 22 Oct the data was downloaded
  in the user's own Chrome browser and copied unchanged into the workspace (see data/raw/*/manifest.json).
* All unit-test data is synthetic and labelled as such in `tests/conftest.py`.
* All dataset codes were confirmed against the Eurostat catalogue on 22 Oct 2026.
