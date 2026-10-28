"""Command-line entry point.

    python -m euconv acquire            download a new raw snapshot
    python -m euconv schema             profile every dataset in the latest snapshot
    python -m euconv coverage           build region-by-year coverage outputs
    python -m euconv extract            EU-27 NUTS2 CSV extracts with labels
    python -m euconv core               cleaned panel and region summary (2_cleaned_data)
    python -m euconv all                acquire, schema, coverage, extract, core
    python -m euconv import-bundle --bundle F.tar   import a browser-fetched snapshot, then schema + coverage

Use --snapshot <id> with schema / coverage to rerun on an older snapshot.
Exit code is non-zero if any stage or any dataset fails.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import acquire as acq
from . import coverage as cov
from . import core as cor
from . import summary as smy
from . import extract as ext
from . import import_bundle as imp
from . import schema as sch
from .config import INTERIM_DIR, LOG_DIR, PROCESSED_DIR, QUALITY_DIR, ROOT, load_config, resolve_snapshot

log = logging.getLogger("euconv")


def _setup_logging() -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = LOG_DIR / f"run_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(path, encoding="utf-8")])
    return path


def run_acquire(cfg: dict) -> tuple[str, bool]:
    snap, manifest = acq.acquire(cfg)
    log.info("Snapshot %s: %d datasets ok, %d failed", snap.name, manifest["n_ok"], manifest["n_failed"])
    for d in manifest["datasets"]:
        if not d["ok"]:
            log.error("  %s (%s): %s", d["code"], d["config_status"], d["error"])
    return snap.name, manifest["n_failed"] == 0


def run_schema(cfg: dict, snapshot: str | None) -> bool:
    snap = resolve_snapshot(snapshot)
    manifest = json.loads((snap / "manifest.json").read_text(encoding="utf-8"))
    countries = set(cfg["project"]["countries"])
    out_dir = QUALITY_DIR
    profiles, ok = {}, True
    for d in manifest["datasets"]:
        if not d["ok"]:
            continue
        code = d["code"]
        try:
            df = sch.read_raw_csv(snap / code / "data.csv.gz")
            profile = sch.profile_dataset(df, countries)
            codelists = sch.load_codelists(snap, code)
            sch.write_profile(code, profile, codelists, out_dir)
            profiles[code] = profile
            log.info("Profiled %s: %d rows, dims %s", code, profile["n_rows"], profile["dimensions"])
        except Exception as exc:
            ok = False
            log.error("Schema stage failed for %s: %s", code, exc)
    (out_dir / "schema_summary.md").write_text(sch.summary_markdown(snap.name, profiles), encoding="utf-8")
    return ok


def run_coverage(cfg: dict, snapshot: str | None) -> bool:
    snap = resolve_snapshot(snapshot)
    countries = set(cfg["project"]["countries"])
    ref_path = ROOT / cfg["project"].get("nuts_reference_file", "_external/nuts2_reference.csv")
    reference = cov.load_reference_codes(ref_path, countries)
    if reference is None:
        log.warning("No NUTS reference list at %s; skipping reference comparison", ref_path)
    out_dir = QUALITY_DIR / "coverage"
    ok = True
    cache: dict[str, object] = {}
    for target in cfg.get("coverage", []):
        code = target["dataset"]
        path = snap / code / "data.csv.gz"
        if not path.exists():
            log.warning("Skipping %s: dataset %s not in snapshot", target["name"], code)
            continue
        try:
            if code not in cache:
                cache[code] = sch.read_raw_csv(path)
            result = cov.build_coverage(cache[code], target["filters"], countries, target["name"], reference)
            cov.write_coverage(result, out_dir)
            s = result["summary"]
            log.info("Coverage %s: %d NUTS2 codes, years %s, %d with a value every year",
                     s["name"], s["n_nuts2_codes"], s["years"], s["n_codes_with_value_every_year"])
        except Exception as exc:
            ok = False
            log.error("Coverage failed for %s: %s", target["name"], exc)
    return ok


def run_extract(cfg: dict, snapshot: str | None) -> bool:
    snap = resolve_snapshot(snapshot)
    manifest = json.loads((snap / "manifest.json").read_text(encoding="utf-8"))
    codes = [d["code"] for d in manifest["datasets"] if d["ok"]]
    try:
        table = ext.run_extracts(snap, codes, set(cfg["project"]["countries"]),
                                 INTERIM_DIR, QUALITY_DIR)
    except Exception as exc:
        log.error("Extract stage failed: %s", exc)
        return False
    for r in table.itertuples():
        log.info("Extract %s: %d raw rows -> %d EU-27 NUTS2 rows, %d regions, years %s",
                 r.dataset, r.rows_raw, r.rows_eu27_nuts2, r.n_regions, r.years)
    return True


def run_core(cfg: dict, snapshot: str | None) -> bool:
    snap = resolve_snapshot(snapshot)
    try:
        info = cor.run_core(snap, cfg, PROCESSED_DIR)
        (PROCESSED_DIR / "SNAPSHOT.txt").write_text(f"Built from raw snapshot {snap.name}\n", encoding="utf-8")
    except Exception as exc:
        log.error("Core stage failed: %s", exc)
        return False
    for r in info.itertuples():
        log.info("Core %s: %d values, %d regions, years %s", r.indicator, r.n_values, r.n_regions_with_any_value, r.years)
    try:
        out = smy.run_summary(snap, cfg, PROCESSED_DIR)
    except Exception as exc:
        log.error("Summary stage failed: %s", exc)
        return False
    flags = [c for c in out.columns if c.startswith("in_")]
    log.info("Region summary: %d regions; %s", len(out), ", ".join(f"{c}={int(out[c].sum())}" for c in flags))
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="euconv", description="EU regional convergence data pipeline")
    parser.add_argument("stage", choices=["acquire", "schema", "coverage", "extract", "core", "all", "import-bundle"])
    parser.add_argument("--snapshot", default="latest", help="snapshot id (default: latest)")
    parser.add_argument("--bundle", help="path to a .tar bundle for import-bundle")
    args = parser.parse_args(argv)
    log_path = _setup_logging()
    cfg = load_config()

    ok = True
    snapshot = args.snapshot
    if args.stage in ("acquire", "all"):
        snapshot, ok_acq = run_acquire(cfg)
        ok &= ok_acq
    if args.stage == "import-bundle":
        if not args.bundle:
            parser.error("import-bundle needs --bundle <file.tar>")
        snap, manifest = imp.import_bundle(Path(args.bundle))
        snapshot = snap.name
        log.info("Imported %s: %d ok, %d failed", snapshot, manifest["n_ok"], manifest["n_failed"])
        ok &= manifest["n_failed"] == 0
    try:
        if args.stage in ("schema", "all", "import-bundle"):
            ok &= run_schema(cfg, snapshot)
        if args.stage in ("coverage", "all", "import-bundle"):
            ok &= run_coverage(cfg, snapshot)
        if args.stage in ("extract", "all", "import-bundle"):
            ok &= run_extract(cfg, snapshot)
        if args.stage in ("core", "all", "import-bundle"):
            ok &= run_core(cfg, snapshot)
    except FileNotFoundError as exc:
        log.error("%s", exc)
        return 1
    log.info("Finished %s; status %s; log at %s", args.stage, "OK" if ok else "WITH ERRORS", log_path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
