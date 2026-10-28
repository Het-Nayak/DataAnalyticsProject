"""Core panel test with a synthetic two-dataset snapshot (no real data)."""

import gzip

from euconv.core import build_core

GDP = """DATAFLOW,LAST UPDATE,freq,unit,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG
X,Y,A,PPS,AT11,2000,100,
X,Y,A,PPS,AT11,2001,110,p
X,Y,A,PPS,AT12,2000,90,
X,Y,A,PPS,AT,2000,95,
"""
LFS = """DATAFLOW,LAST UPDATE,freq,sex,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG
X,Y,A,T,AT11,1999,7,
X,Y,A,T,AT11,2000,8,u
X,Y,A,T,HU10,2000,9,
X,Y,A,F,AT11,2000,5,
"""


def test_core_panel(tmp_path, eu27):
    for code, text in [("gdp", GDP), ("lfs", LFS)]:
        (tmp_path / code).mkdir()
        (tmp_path / code / "data.csv.gz").write_bytes(gzip.compress(text.encode()))
    cfg = {"project": {"countries": sorted(eu27)},
           "core_settings": {"region_reference": "gdp", "first_year": 2000, "last_year": 2001},
           "core": [{"indicator": "gdp", "label": "g", "dataset": "gdp", "filters": {"unit": "PPS"}},
                    {"indicator": "u", "label": "u", "dataset": "lfs", "filters": {"sex": "T"}}]}
    wide, long, info = build_core(tmp_path, cfg)
    assert list(wide["geo"].unique()) == ["AT11", "AT12"]            # region set from GDP only
    assert len(wide) == 4                                            # 2 regions x 2 years, gaps kept as rows
    row = wide[(wide.geo == "AT11") & (wide.year == "2000")].iloc[0]
    assert row["gdp"] == 100 and row["u"] == 8                       # sex filter applied, 1999 dropped
    assert wide[(wide.geo == "AT12") & (wide.year == "2001")]["gdp"].isna().all()
    assert info.set_index("indicator").loc["u", "old_nuts_codes_left_out"] == "HU10"
    assert long.loc[(long.geo == "AT11") & (long.indicator == "u"), "flag"].tolist() == ["u"]
