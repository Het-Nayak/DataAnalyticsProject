"""Stage 1-2 (alternative route): import a snapshot bundle fetched outside the pipeline.

Purpose:  when the machine running the pipeline cannot reach Eurostat, the same API requests can be
          made from a browser and saved as one .tar bundle (layout: manifest.json, <code>/data.csv.gz,
          <code>/structure.xml). This command turns that bundle into a normal raw snapshot.
Inputs:   path to the .tar bundle
Outputs:  1_raw_data/<snapshot_id>/ (same layout as `acquire`), 1_raw_data/LATEST
Checks:   every file listed in the manifest must be in the bundle and match its byte count and SHA-256;
          data files must be gzip and start with an SDMX-CSV header; snapshot is never overwritten.
Failures: any mismatch stops the import before anything is written to 1_raw_data.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import tarfile
from pathlib import Path, PurePosixPath

from .acquire import AcquisitionError, check_sdmx_csv_header
from .config import LATEST_POINTER, RAW_DIR


def import_bundle(bundle: Path, raw_dir: Path = RAW_DIR) -> tuple[Path, dict]:
    with tarfile.open(bundle) as tar:
        members = {}
        for m in tar.getmembers():
            p = PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts or not m.isfile():
                raise AcquisitionError(f"unsafe or unexpected entry in bundle: {m.name!r}")
            members[str(p)] = tar.extractfile(m).read()

    if "manifest.json" not in members:
        raise AcquisitionError("bundle has no manifest.json")
    manifest = json.loads(members["manifest.json"])
    snapshot_id = manifest["snapshot_id"]
    snap = raw_dir / snapshot_id
    if snap.exists():
        raise AcquisitionError(f"Snapshot {snap} already exists; raw data is never overwritten.")

    for ds in manifest["datasets"]:
        if not ds.get("ok"):
            continue
        for f in ds["files"]:
            name = f"{ds['code']}/{f['file']}"
            data = members.get(name)
            if data is None:
                raise AcquisitionError(f"{name} listed in manifest but missing from bundle")
            if len(data) != f["bytes_received"]:
                raise AcquisitionError(f"{name}: size {len(data)} != manifest {f['bytes_received']}")
            if hashlib.sha256(data).hexdigest() != f["sha256_received"]:
                raise AcquisitionError(f"{name}: SHA-256 does not match manifest")
            if f["file"] == "data.csv.gz":
                with gzip.open(__import__("io").BytesIO(data), "rt", encoding="utf-8-sig") as fh:
                    check_sdmx_csv_header(fh.readline())

    staging = raw_dir / f".{snapshot_id}.incomplete"
    if staging.exists():
        shutil.rmtree(staging)
    for name, data in members.items():
        dest = staging / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    manifest["imported_from_bundle"] = bundle.name
    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    staging.rename(snap)
    if manifest.get("n_ok", 0) > 0:
        (raw_dir / LATEST_POINTER.name).write_text(snapshot_id + "\n", encoding="utf-8")
    return snap, manifest
