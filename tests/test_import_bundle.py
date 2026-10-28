"""Bundle import tests with a synthetic bundle (no real data)."""

import gzip
import hashlib
import io
import json
import tarfile

import pytest

from euconv.acquire import AcquisitionError
from euconv.import_bundle import import_bundle

CSV = b"DATAFLOW,LAST UPDATE,freq,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG\nX,Y,A,AT11,2000,1,\n"


def _bundle(tmp_path, tamper=False, extra_name=None):
    gz = gzip.compress(CSV)
    manifest = {"snapshot_id": "B1", "n_ok": 1, "n_failed": 0, "datasets": [{"code": "t", "ok": True, "files": [
        {"file": "data.csv.gz", "bytes_received": len(gz), "sha256_received": hashlib.sha256(gz).hexdigest()}]}]}
    path = tmp_path / "b.tar"
    with tarfile.open(path, "w") as tar:
        for name, data in [("manifest.json", json.dumps(manifest).encode()),
                           ("t/data.csv.gz", gz + (b"x" if tamper else b"")),
                           *([(extra_name, b"z")] if extra_name else [])]:
            info = tarfile.TarInfo(name); info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


def test_import_ok(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir()
    snap, _ = import_bundle(_bundle(tmp_path), raw_dir=raw)
    assert gzip.decompress((snap / "t" / "data.csv.gz").read_bytes()) == CSV
    assert (raw / "LATEST").read_text().strip() == "B1"


def test_import_rejects_tampered_file(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir()
    with pytest.raises(AcquisitionError, match="size|SHA-256"):
        import_bundle(_bundle(tmp_path, tamper=True), raw_dir=raw)
    assert not any(raw.iterdir())


def test_import_rejects_path_traversal(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir()
    with pytest.raises(AcquisitionError, match="unsafe"):
        import_bundle(_bundle(tmp_path, extra_name="../evil.txt"), raw_dir=raw)
