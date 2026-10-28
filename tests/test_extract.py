"""Extract-stage tests on synthetic data (see conftest.py)."""

import math

from euconv.extract import build_extract
from euconv.schema import read_raw_csv


def test_extract_keeps_only_eu27_nuts2_and_never_zero_fills(synthetic_csv, eu27):
    codelists = {"UNIT": {"PPS_HAB": "PPS per inhabitant"}, "GEO": {"AT11": "Burgenland"}}
    out, counts = build_extract(read_raw_csv(synthetic_csv), codelists, eu27)
    assert set(out["geo"]) == {"AT11", "AT12", "PT1A"}       # DEZZ, AT, EU27_2020, EA20 dropped
    assert counts["rows_raw"] == 11 and counts["rows_eu27_nuts2"] == 7
    assert counts["rows_empty_value"] == 1 and counts["rows_unparseable_value"] == 1
    bad = out[out["value_raw"] == "1.2.3"].iloc[0]
    assert math.isnan(bad["value"])                           # unparseable -> empty, original kept
    assert (out["value"] == 0).sum() == 0
    assert out.loc[out.geo == "AT11", "geo_label"].iloc[0] == "Burgenland"
    assert "unit_label" in out.columns and "freq" not in out.columns      # freq always 'A' -> dropped
    assert "value_raw" in out.columns                                     # kept: one value unparseable
    assert out.loc[out.geo == "PT1A", "flag"].iloc[0] == "bp"
