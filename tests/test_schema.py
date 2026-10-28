"""Schema-stage tests on synthetic data (see conftest.py)."""

import gzip

import pytest

from euconv.schema import (SchemaError, classify_geo, dimension_columns, parse_codelists, parse_flags,
                           parse_values, profile_dataset, read_raw_csv)


def test_codes_stay_text_and_na_code_survives(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("freq,geo,nace_r2,TIME_PERIOD,OBS_VALUE\nA,NA,C10-C12,2000,5\nA,AT11,01,2001,\n")
    df = read_raw_csv(p)
    assert df["geo"].tolist() == ["NA", "AT11"]            # "NA" not turned into missing
    assert df["nace_r2"].tolist() == ["C10-C12", "01"]       # leading zero kept
    assert df["TIME_PERIOD"].tolist() == ["2000", "2001"]    # years kept as published text


def test_reads_gzip(tmp_path, synthetic_csv):
    gz = tmp_path / "data.csv.gz"
    gz.write_bytes(gzip.compress(synthetic_csv.read_bytes()))
    assert len(read_raw_csv(gz)) == 11


def test_missing_required_columns(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("geo,year,value\nAT11,2000,1\n")
    with pytest.raises(SchemaError):
        read_raw_csv(p)


def test_dimension_columns(synthetic_csv):
    assert dimension_columns(read_raw_csv(synthetic_csv)) == ["freq", "unit", "geo"]


def test_parse_values_reports_unparseable_and_never_zero_fills(synthetic_csv):
    df = read_raw_csv(synthetic_csv)
    values, bad = parse_values(df["OBS_VALUE"])
    assert int(bad.sum()) == 1                                # "1.2.3"
    assert values.isna().sum() == 2                           # empty + unparseable stay missing
    assert (values == 0).sum() == 0                           # nothing became zero


@pytest.mark.parametrize("flag,expected", [("", set()), ("p", {"p"}), ("bp", {"b", "p"}),
                                           (" e ", {"e"}), (None, set())])
def test_parse_flags(flag, expected):
    assert parse_flags(flag) == expected


@pytest.mark.parametrize("code,level", [
    ("AT", "country"), ("AT1", "nuts1"), ("AT11", "nuts2"), ("AT111", "nuts3"),
    ("EL30", "nuts2"), ("PT1A", "nuts2"), ("DEZZ", "nuts2_extra_regio"), ("DEZ", "nuts1_extra_regio"),
    ("FRXX", "nuts2_not_regionalised"), ("EU27_2020", "aggregate_or_other"), ("EA20", "outside_scope"), ("CH01", "outside_scope"),
    ("NA", "outside_scope"), ("", "aggregate_or_other"),
])
def test_classify_geo(code, level, eu27):
    assert classify_geo(code, eu27) == level


def test_profile_counts(synthetic_csv, eu27):
    p = profile_dataset(read_raw_csv(synthetic_csv), eu27)
    assert p["n_rows"] == 11
    assert p["observation_key"] == ["freq", "unit", "geo", "TIME_PERIOD"]
    assert p["values"]["n_empty"] == 1
    assert p["values"]["n_unparseable"] == 1
    assert p["duplicate_keys"]["n_rows_in_duplicate_keys"] == 0
    assert p["flags"]["letters"] == {"b": 1, "p": 2}
    assert p["geo"]["codes_by_level"]["nuts2"] == 3


def test_profile_detects_duplicate_keys(tmp_path, eu27):
    p = tmp_path / "dup.csv"
    p.write_text("freq,geo,TIME_PERIOD,OBS_VALUE\nA,AT11,2000,1\nA,AT11,2000,2\n")
    prof = profile_dataset(read_raw_csv(p), eu27)
    assert prof["duplicate_keys"]["n_rows_in_duplicate_keys"] == 2


def test_parse_codelists(tmp_path):
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<m:Structure xmlns:m="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
             xmlns:s="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure"
             xmlns:c="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common">
 <m:Structures><s:Codelists>
  <s:Codelist id="UNIT" agencyID="ESTAT" version="1.0">
   <c:Name xml:lang="en">Unit of measure</c:Name>
   <s:Code id="PPS_HAB"><c:Name xml:lang="de">KKS je Einwohner</c:Name><c:Name xml:lang="en">PPS per inhabitant</c:Name></s:Code>
   <s:Code id="EUR_HAB"><c:Name xml:lang="en">Euro per inhabitant</c:Name></s:Code>
  </s:Codelist>
 </s:Codelists></m:Structures>
</m:Structure>"""
    p = tmp_path / "structure.xml"
    p.write_text(xml, encoding="utf-8")
    cl = parse_codelists(p)
    assert cl["UNIT"] == {"PPS_HAB": "PPS per inhabitant", "EUR_HAB": "Euro per inhabitant"}
