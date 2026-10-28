"""Acquisition tests with a fake HTTP session: no network, synthetic responses only."""

import gzip
import hashlib
import json

import pytest

from euconv.acquire import AcquisitionError, acquire, data_url, structure_url
from euconv.config import load_config

CSV = b"DATAFLOW,LAST UPDATE,freq,unit,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG\nX,Y,A,U,AT11,2000,1,\n"
XML = b"<Structure/>"


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200):
        self.body, self.status_code = body, status
        self.headers = {"Content-Type": "text/csv"}
        self.text = body.decode()

    def iter_content(self, chunk_size):
        for i in range(0, len(self.body), 7):    # small chunks to exercise streaming
            yield self.body[i:i + 7]


class FakeSession:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, url, stream, timeout):
        self.calls.append(url)
        for fragment, resp in self.routes.items():
            if fragment in url:
                return resp
        return FakeResponse(b"not found", 404)


def _cfg(codes):
    return {"api": {"base_url": "https://example.test/sdmx/2.1", "timeout_seconds": 5},
            "datasets": [{"code": c, "title": c, "status": "verified-code", "enabled": True} for c in codes]}


def test_urls():
    assert data_url("B", "nama_10r_2gdp") == "B/data/NAMA_10R_2GDP?format=SDMX-CSV"
    assert structure_url("B", "nama_10r_2gdp") == "B/datastructure/ESTAT/NAMA_10R_2GDP/latest?references=children"


def test_snapshot_manifest_and_checksum(tmp_path):
    session = FakeSession({"datastructure/ESTAT/GOOD": FakeResponse(XML), "data/GOOD": FakeResponse(CSV)})
    snap, manifest = acquire(_cfg(["good"]), session=session, raw_dir=tmp_path, snapshot_id="S1")
    assert manifest["n_ok"] == 1 and manifest["n_failed"] == 0
    stored = gzip.decompress((snap / "good" / "data.csv.gz").read_bytes())
    assert stored == CSV                                        # byte-for-byte as received
    files = {f["file"]: f for f in manifest["datasets"][0]["files"]}
    assert files["data.csv.gz"]["sha256_received"] == hashlib.sha256(CSV).hexdigest()
    assert json.loads((snap / "manifest.json").read_text())["snapshot_id"] == "S1"
    assert (tmp_path / "LATEST").read_text().strip() == "S1"


def test_failure_recorded_others_continue(tmp_path):
    session = FakeSession({"datastructure/ESTAT/GOOD": FakeResponse(XML), "data/GOOD": FakeResponse(CSV)})
    _, manifest = acquire(_cfg(["missing", "good"]), session=session, raw_dir=tmp_path, snapshot_id="S2")
    by_code = {d["code"]: d for d in manifest["datasets"]}
    assert not by_code["missing"]["ok"] and "HTTP 404" in by_code["missing"]["error"]
    assert by_code["good"]["ok"]
    assert manifest["n_failed"] == 1


def test_non_csv_response_rejected(tmp_path):
    session = FakeSession({"datastructure/ESTAT/ASYNC": FakeResponse(XML),
                           "data/ASYNC": FakeResponse(b"<message>queued, key 123</message>")})
    _, manifest = acquire(_cfg(["async"]), session=session, raw_dir=tmp_path, snapshot_id="S3")
    assert "not SDMX-CSV" in manifest["datasets"][0]["error"]
    assert not (tmp_path / "LATEST").exists()                  # no successful dataset, pointer untouched


def test_raw_snapshot_never_overwritten(tmp_path):
    (tmp_path / "S4").mkdir()
    with pytest.raises(AcquisitionError, match="never overwritten"):
        acquire(_cfg(["good"]), session=FakeSession({}), raw_dir=tmp_path, snapshot_id="S4")


def test_project_config_is_valid():
    cfg = load_config()
    assert "nama_10r_2gdp" in {d["code"] for d in cfg["datasets"]}
    assert len(cfg["project"]["countries"]) == 27


def test_url_with_server_side_key():
    assert data_url("B", "demo_r_d2jan", "A...TOTAL.") == "B/data/DEMO_R_D2JAN/A...TOTAL.?format=SDMX-CSV"
