"""Assemble a raw snapshot from Eurostat files downloaded by hand (browser links).

Use when the pipeline machine cannot reach Eurostat. Each file must be the exact download from
  https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/<CODE>[/<KEY>]?format=SDMX-CSV&compressed=true
Eurostat names these estat_<code>_en.csv.gz (or estat_<code>_filtered_en.csv.gz when a key is used).

    python scripts/import_downloads.py --dir <folder with estat_*.csv.gz> [--labels labels.txt] [--mtimes mtimes.json]

Writes 1_raw_data/<snapshot_id>/<code>/data.csv.gz (bytes unchanged), manifest.json with SHA-256 per file,
optional labels.json (code -> English label), and updates 1_raw_data/LATEST. Never overwrites a snapshot.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from euconv.acquire import check_sdmx_csv_header  # noqa: E402
from euconv.config import RAW_DIR, load_config  # noqa: E402

BASE = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1"
NAME = re.compile(r"^estat_(?P<code>[a-z0-9_]+?)(?P<filtered>_filtered)?_en\.csv\.gz$")


def parse_labels(path: Path) -> dict[str, dict[str, str]]:
    """Lines 'CODELIST|code|label'. 'G' = GEO. ' EQ ', ' AND ', ' SEMI ' undo transport escaping."""
    out: dict[str, dict[str, str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        cl, code, label = line.split("|", 2)
        cl = "GEO" if cl == "G" else cl
        label = label.replace(" SEMI ", ";").replace(" EQ ", "=").replace(" AND ", "&").replace("\u2014", "-")
        out.setdefault(cl, {})[code] = label
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--labels", type=Path)
    ap.add_argument("--mtimes", type=Path, help="JSON {filename: device mtime in ms} as reported by the download tool")
    args = ap.parse_args()

    cfg = load_config()
    keys = {d["code"]: d.get("server_side_key") for d in cfg["datasets"]}
    titles = {d["code"]: d["title"] for d in cfg["datasets"]}
    mtimes = json.loads(args.mtimes.read_text()) if args.mtimes else {}

    files = sorted(p for p in args.dir.glob("estat_*_en.csv.gz"))
    if not files:
        print("no estat_*_en.csv.gz files found", file=sys.stderr)
        return 1
    times = [mtimes.get(p.name) for p in files if mtimes.get(p.name)]
    first = datetime.fromtimestamp(min(times) / 1000, timezone.utc) if times else datetime.now(timezone.utc)
    snapshot_id = first.strftime("%Y%m%dT%H%M%SZ")
    snap = RAW_DIR / snapshot_id
    if snap.exists():
        print(f"{snap} already exists; raw data is never overwritten", file=sys.stderr)
        return 1
    staging = RAW_DIR / f".{snapshot_id}.incomplete"
    shutil.rmtree(staging, ignore_errors=True)

    manifest = {"snapshot_id": snapshot_id, "source": "Eurostat dissemination API, SDMX 2.1", "base_url": BASE,
                "retrieval_method": "direct download links opened in the user's Chrome; files copied unchanged "
                                    "(the AI workspace could not reach Eurostat)",
                "assembled_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datasets": []}
    for p in files:
        m = NAME.match(p.name)
        code = m.group("code")
        key = keys.get(code) if m.group("filtered") else None
        if m.group("filtered") and not key:
            print(f"{p.name}: filtered download but no server_side_key in config for {code}", file=sys.stderr)
            return 1
        data = p.read_bytes()
        with gzip.open(p, "rt", encoding="utf-8-sig") as fh:
            check_sdmx_csv_header(fh.readline())
        dest = staging / code / "data.csv.gz"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        mt = mtimes.get(p.name)
        manifest["datasets"].append({
            "code": code, "title": titles.get(code, ""), "server_side_key": key, "ok": True,
            "files": [{"file": "data.csv.gz", "original_filename": p.name,
                       "url": f"{BASE}/data/{code.upper()}{'/' + key if key else ''}?format=SDMX-CSV&compressed=true",
                       "downloaded_at_utc": datetime.fromtimestamp(mt / 1000, timezone.utc).isoformat(timespec="seconds") if mt else None,
                       "bytes_received": len(data), "sha256_received": hashlib.sha256(data).hexdigest(),
                       "stored_gzipped": True, "note": "gzip produced by Eurostat (compressed=true); sha256 of the gzip bytes"}]})
    manifest["n_ok"] = len(manifest["datasets"])
    manifest["n_failed"] = 0
    if args.labels:
        cls = parse_labels(args.labels)
        (staging / "labels.json").write_text(json.dumps({
            "source": f"{BASE}/codelist/ESTAT/<CODELIST>/latest (English names), fetched via the user's Chrome",
            "note": "Only codes present in this snapshot (GEO: EU-27 NUTS2 codes). Em dashes in labels replaced by hyphens.",
            "codelists": cls}, indent=1, ensure_ascii=False), encoding="utf-8")
    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    staging.rename(snap)
    (RAW_DIR / "LATEST").write_text(snapshot_id + "\n", encoding="utf-8")
    print(f"snapshot {snapshot_id}: {manifest['n_ok']} datasets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
