"""Configuration loading and project paths.

Purpose: one place that knows where files live and what the pipeline should fetch.
Input:   config/datasets.toml
Output:  a validated dict; constants for every data and report folder.
Failure: raises ConfigError with a plain message if the config is incomplete or inconsistent.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "datasets.toml"

RAW_DIR = ROOT / "1_raw_data"                                # immutable snapshots, never edited
PROCESSED_DIR = ROOT / "2_cleaned_data"                      # final files handed to the team
QUALITY_DIR = ROOT / "3_report_data_cleaning" / "evidence"   # schema profiles, coverage, row counts
INTERIM_DIR = ROOT / "_intermediate"                         # large per-dataset extracts (not in git)
EXTERNAL_DIR = ROOT / "_external"                            # optional hand-added reference files
LOG_DIR = ROOT / "_logs"                                     # run logs (not in git)

LATEST_POINTER = RAW_DIR / "LATEST"


class ConfigError(ValueError):
    """Raised when config/datasets.toml is missing required content."""


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    validate_config(cfg)
    return cfg


def validate_config(cfg: dict) -> None:
    for section in ("project", "api", "datasets"):
        if section not in cfg:
            raise ConfigError(f"config is missing the [{section}] section")

    countries = cfg["project"].get("countries", [])
    if not countries or any(len(c) != 2 or not c.isupper() for c in countries):
        raise ConfigError("project.countries must be a non-empty list of two-letter upper-case codes")
    if len(set(countries)) != len(countries):
        raise ConfigError("project.countries contains duplicates")

    codes = []
    for ds in cfg["datasets"]:
        for key in ("code", "title", "status", "enabled"):
            if key not in ds:
                raise ConfigError(f"dataset entry {ds!r} is missing '{key}'")
        if ds["status"] not in {"verified-code", "unverified"}:
            raise ConfigError(f"dataset {ds['code']}: status must be 'verified-code' or 'unverified'")
        if ds["code"] != ds["code"].lower():
            raise ConfigError(f"dataset {ds['code']}: use the lower-case Eurostat code")
        codes.append(ds["code"])
    if len(set(codes)) != len(codes):
        raise ConfigError("duplicate dataset codes in config")

    names = []
    for cov in cfg.get("coverage", []):
        for key in ("name", "dataset", "filters"):
            if key not in cov:
                raise ConfigError(f"coverage entry {cov!r} is missing '{key}'")
        if cov["dataset"] not in codes:
            raise ConfigError(f"coverage '{cov['name']}' refers to unknown dataset '{cov['dataset']}'")
        names.append(cov["name"])
    if len(set(names)) != len(names):
        raise ConfigError("duplicate coverage names in config")


def enabled_datasets(cfg: dict) -> list[dict]:
    return [ds for ds in cfg["datasets"] if ds["enabled"]]


def resolve_snapshot(snapshot: str | None) -> Path:
    """Return the raw snapshot folder. 'latest' or None reads 1_raw_data/LATEST."""
    if snapshot in (None, "latest"):
        if not LATEST_POINTER.exists():
            raise FileNotFoundError("No snapshot yet. Run: python -m euconv acquire")
        snapshot = LATEST_POINTER.read_text(encoding="utf-8").strip()
    path = RAW_DIR / snapshot
    if not path.is_dir():
        raise FileNotFoundError(f"Snapshot folder not found: {path}")
    return path
