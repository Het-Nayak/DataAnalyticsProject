"""Coverage-stage tests on synthetic data (see conftest.py)."""

import pytest

from euconv.coverage import CoverageError, build_coverage, load_reference_codes, write_coverage
from euconv.schema import read_raw_csv


def test_matrix_presence_only(synthetic_csv, eu27):
    res = build_coverage(read_raw_csv(synthetic_csv), {"freq": "A", "unit": "PPS_HAB"}, eu27, "t")
    m = res["matrix"]
    assert list(m.index) == ["AT11", "AT12", "PT1A"]          # DEZZ, AT, EU27_2020, EA20 excluded
    assert list(m.columns) == ["2000", "2001"]
    assert m.loc["AT11"].tolist() == [1, 1]
    assert m.loc["AT12"].tolist() == [1, 0]                    # empty value -> not present
    assert m.loc["PT1A"].tolist() == [0, 1]                    # no row in 2000 -> not present
    s = res["summary"]
    assert s["n_codes_with_value_every_year"] == 1
    assert set(s["codes_with_partial_years"]) == {"AT12", "PT1A"}
    assert s["geo_exclusions"]["extra_regio_codes_excluded"] == ["DEZZ"]
    assert s["flag_letters_on_values"] == {"b": 1, "p": 2}


def test_by_country(synthetic_csv, eu27):
    bc = build_coverage(read_raw_csv(synthetic_csv), {"unit": "PPS_HAB"}, eu27, "t")["by_country"]
    at_2001 = bc[(bc.country == "AT") & (bc.year == "2001")].iloc[0]
    assert at_2001.n_regions_with_value == 1 and at_2001.n_regions_seen_ever == 2
    assert at_2001.share_with_value == 0.5


def test_unknown_filter_dimension_stops(synthetic_csv, eu27):
    with pytest.raises(CoverageError, match="filter dimension 'sex'"):
        build_coverage(read_raw_csv(synthetic_csv), {"sex": "T"}, eu27, "t")


def test_unknown_filter_value_stops(synthetic_csv, eu27):
    with pytest.raises(CoverageError, match="value 'XYZ'"):
        build_coverage(read_raw_csv(synthetic_csv), {"unit": "XYZ"}, eu27, "t")


def test_missing_filter_causes_duplicate_key_error(synthetic_csv, eu27):
    with pytest.raises(CoverageError, match="unit"):
        build_coverage(read_raw_csv(synthetic_csv), {"freq": "A"}, eu27, "t")   # both units remain


def test_reference_comparison(synthetic_csv, eu27, tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("code,label\nAT11,x\nAT12,y\nAT13,z\nAT1,w\n")
    codes = load_reference_codes(ref, eu27)
    assert codes == {"AT11", "AT12", "AT13"}                  # NUTS1 row ignored
    s = build_coverage(read_raw_csv(synthetic_csv), {"unit": "PPS_HAB"}, eu27, "t", codes)["summary"]
    assert s["reference_comparison"]["in_data_not_in_reference"] == ["PT1A"]
    assert s["reference_comparison"]["in_reference_not_in_data"] == ["AT13"]


def test_write_outputs(synthetic_csv, eu27, tmp_path):
    res = build_coverage(read_raw_csv(synthetic_csv), {"unit": "PPS_HAB"}, eu27, "gdp_test")
    out = tmp_path / "coverage"
    write_coverage(res, out)
    assert {p.name for p in out.iterdir()} == {
        "gdp_test_matrix.csv", "gdp_test_by_country.csv", "gdp_test_summary.json"}
