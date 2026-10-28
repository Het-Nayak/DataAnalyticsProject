"""Shared fixtures.

IMPORTANT: every table here is SYNTHETIC. It imitates the SDMX-CSV layout so the code paths can be
tested without network access. None of these numbers are Eurostat data and none may be reported.
"""

import pytest

EU27 = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU",
        "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}

SYNTHETIC_CSV = """DATAFLOW,LAST UPDATE,freq,unit,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,AT11,2000,100,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,AT11,2001,110,p
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,AT12,2000,90,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,AT12,2001,,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,PT1A,2001,50,bp
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,DEZZ,2000,1,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,AT,2000,95,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,EU27_2020,2000,80,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,PPS_HAB,EA20,2000,85,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,EUR_HAB,AT11,2000,120,
ESTAT:TEST(1.0),01/01/26 23:00:00,A,EUR_HAB,AT11,2001,1.2.3,
"""


@pytest.fixture
def eu27():
    return set(EU27)


@pytest.fixture
def synthetic_csv(tmp_path):
    p = tmp_path / "data.csv"
    p.write_text(SYNTHETIC_CSV, encoding="utf-8")
    return p
