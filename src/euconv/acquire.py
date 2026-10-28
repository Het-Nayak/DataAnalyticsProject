"""Stage 1-2: acquire datasets from the Eurostat SDMX 2.1 API and preserve them as an immutable snapshot.

Purpose:  download each enabled dataset exactly as Eurostat serves it, plus its structure
          (dimensions and code lists), and record enough provenance to prove what was used.
Inputs:   config/datasets.toml
Outputs:  1_raw_data/<snapshot_id>/<code>/data.csv.gz        SDMX-CSV, byte-for-byte as received (gzipped)
          1_raw_data/<snapshot_id>/<code>/structure.xml      data structure definition + code lists
          1_raw_data/<snapshot_id>/manifest.json             URL, UTC time, HTTP status, bytes, sha256 per file
          1_raw_data/LATEST                                  name of the newest complete snapshot
Checks:   response looks like SDMX-CSV (header contains TIME_PERIOD and OBS_VALUE); HTTP status 200;
          snapshot folder must not already exist (raw data is never overwritten).
Failures: a dataset that fails is recorded in the manifest with its error; other datasets continue;
          the command exits non-zero so a failed download cannot go unnoticed.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .config import LATEST_POINTER, RAW_DIR, enabled_datasets

log = logging.getLogger(__name__)

REQUIRED_CSV_COLUMNS = ("TIME_PERIOD", "OBS_VALUE")


class AcquisitionError(RuntimeError):
    pass


# --- URL builders (SDMX 2.1 REST, Eurostat dissemination API) -----------------------------

def data_url(base_url: str, code: str, key: str | None = None) -> str:
    """key = optional SDMX series key (dots between dimensions, empty = all), e.g. 'A...TOTAL.'"""
    path = f"{code.upper()}/{key}" if key else code.upper()
    return f"{base_url}/data/{path}?format=SDMX-CSV"


def structure_url(base_url: str, code: str) -> str:
    # references=children returns the DSD together with its code lists (labels for every code)
    return f"{base_url}/datastructure/ESTAT/{code.upper()}/latest?references=children"


# --- helpers ----------------------------------------------------------------------------

def new_snapshot_id(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.strftime("%Y%m%dT%H%M%SZ")


def check_sdmx_csv_header(first_line: str) -> None:
    header = [c.strip().strip('"') for c in first_line.strip().split(",")]
    missing = [c for c in REQUIRED_CSV_COLUMNS if c not in header]
    if missing:
        raise AcquisitionError(
            "Response is not SDMX-CSV (missing columns "
            f"{missing}). First line was: {first_line[:200]!r}. Large datasets may be served "
            "asynchronously by Eurostat; see README 'Troubleshooting'."
        )


def _download(session, url: str, dest: Path, timeout: int, gzip_output: bool, validate_csv: bool) -> dict:
    """Stream url into dest. Hash the bytes exactly as received, before any compression."""
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    resp = session.get(url, stream=True, timeout=timeout)
    status = resp.status_code
    if status != 200:
        snippet = resp.text[:300] if hasattr(resp, "text") else ""
        raise AcquisitionError(f"HTTP {status} for {url}. Body starts: {snippet!r}")

    sha = hashlib.sha256()
    n_bytes = 0
    tmp = dest.with_suffix(dest.suffix + ".part")
    opener = (lambda p: gzip.GzipFile(filename="", mode="wb", fileobj=open(p, "wb"), mtime=0)) if gzip_output \
        else (lambda p: open(p, "wb"))
    header_checked = not validate_csv
    head = b""   # bytes held back until the first full line can be checked
    out = opener(tmp)
    try:
        for chunk in resp.iter_content(chunk_size=1 << 20):
            if not chunk:
                continue
            sha.update(chunk)
            n_bytes += len(chunk)
            if not header_checked:
                head += chunk
                if b"\n" not in head and len(head) < 65536:
                    continue
                check_sdmx_csv_header(head.split(b"\n", 1)[0].decode("utf-8-sig", errors="replace"))
                header_checked = True
                chunk, head = head, b""
            out.write(chunk)
        if not header_checked and head:   # response shorter than one line
            check_sdmx_csv_header(head.decode("utf-8-sig", errors="replace"))
            out.write(head)
    finally:
        fileobj = getattr(out, "fileobj", None)
        out.close()
        if fileobj is not None:
            fileobj.close()
    if n_bytes == 0:
        tmp.unlink(missing_ok=True)
        raise AcquisitionError(f"Empty response for {url}")
    os.replace(tmp, dest)
    return {
        "file": dest.name,
        "url": url,
        "http_status": status,
        "content_type": resp.headers.get("Content-Type", "") if hasattr(resp, "headers") else "",
        "retrieved_at_utc": retrieved_at,
        "bytes_received": n_bytes,
        "sha256_received": sha.hexdigest(),
        "stored_gzipped": gzip_output,
    }


def acquire(cfg: dict, session=None, raw_dir: Path = RAW_DIR, snapshot_id: str | None = None) -> tuple[Path, dict]:
    """Download every enabled dataset into a new snapshot folder. Returns (snapshot_path, manifest)."""
    if session is None:
        import requests
        session = requests.Session()
        session.headers["User-Agent"] = cfg["api"].get("user_agent", "eu-convergence")

    base = cfg["api"]["base_url"].rstrip("/")
    timeout = int(cfg["api"].get("timeout_seconds", 300))
    snapshot_id = snapshot_id or new_snapshot_id()
    snap = raw_dir / snapshot_id
    if snap.exists():
        raise AcquisitionError(f"Snapshot {snap} already exists; raw data is never overwritten.")
    staging = raw_dir / f".{snapshot_id}.incomplete"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    manifest = {
        "snapshot_id": snapshot_id,
        "source": "Eurostat dissemination API, SDMX 2.1",
        "base_url": base,
        "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": [],
    }
    for ds in enabled_datasets(cfg):
        code = ds["code"]
        entry = {"code": code, "title": ds["title"], "config_status": ds["status"],
                 "server_side_key": ds.get("server_side_key"), "files": [], "ok": False}
        folder = staging / code
        folder.mkdir()
        try:
            log.info("Downloading structure for %s", code)
            entry["files"].append(_download(session, structure_url(base, code), folder / "structure.xml",
                                            timeout, gzip_output=False, validate_csv=False))
            log.info("Downloading data for %s", code)
            entry["files"].append(_download(session, data_url(base, code, ds.get("server_side_key")), folder / "data.csv.gz",
                                            timeout, gzip_output=True, validate_csv=True))
            entry["ok"] = True
        except Exception as exc:  # recorded, never swallowed: the run exits non-zero
            entry["error"] = f"{type(exc).__name__}: {exc}"
            log.error("FAILED %s: %s", code, entry["error"])
        manifest["datasets"].append(entry)

    manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    manifest["n_ok"] = sum(d["ok"] for d in manifest["datasets"])
    manifest["n_failed"] = sum(not d["ok"] for d in manifest["datasets"])
    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    os.replace(staging, snap)  # snapshot appears only once complete
    if manifest["n_ok"] > 0:
        latest = raw_dir / LATEST_POINTER.name
        latest.write_text(snapshot_id + "\n", encoding="utf-8")
    return snap, manifest
