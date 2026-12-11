"""Extract, transform and load the Palmer Penguins data.

The pipeline reads a penguins CSV, cleans it, and writes the average body
mass (in kilograms) for every species/island combination.

Configuration comes from environment variables (see .env.example):
    INPUT_PATH  CSV to read      (default: data/penguins_sample.csv)
    OUTPUT_DIR  folder to write  (default: output)
"""
from __future__ import annotations

import csv
import logging
import math
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("penguin_etl")

DEFAULT_INPUT = "data/penguins_sample.csv"
DEFAULT_OUTPUT_DIR = "output"
OUTPUT_FILENAME = "penguin_summary.csv"
OUTPUT_COLUMNS = ["species", "island", "count", "avg_body_mass_kg"]
REQUIRED_COLUMNS = ["species", "island", "body_mass_g", "sex"]
MISSING_MARKERS = {"", "na", "nan", "null", "none"}
GRAMS_PER_KG = 1000.0


@dataclass
class TransformResult:
    """Output of the transform stage."""

    summary: list[dict]
    duplicates_removed: int = 0
    rejected: list[tuple[int, str]] = field(default_factory=list)  # (row number after de-duplication, reason)
    valid_records: int = 0


# --------------------------------------------------------------------------- #
# Extract
# --------------------------------------------------------------------------- #
def extract(path: str | Path) -> list[dict]:
    """Read the CSV at `path` and return one dict of strings per data row.

    Raises FileNotFoundError if the file is absent and ValueError if a
    required column is missing from the header.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Input is missing required column(s): {', '.join(missing)}")
        return list(reader)


# --------------------------------------------------------------------------- #
# Transform
# --------------------------------------------------------------------------- #
def _is_missing(value: str | None) -> bool:
    return value is None or value.strip().lower() in MISSING_MARKERS


def remove_duplicates(rows: list[dict]) -> tuple[list[dict], int]:
    """Keep the first copy of every identical row; return (rows, number removed)."""
    seen: set[tuple] = set()
    unique: list[dict] = []
    for row in rows:
        key = tuple((k, (v or "").strip()) for k, v in sorted(row.items()))
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique, len(rows) - len(unique)


def clean_row(row: dict) -> dict:
    """Validate one raw row and return a typed record.

    Converts body mass from grams (text) to kilograms (float) and lower-cases
    the sex field (None when unknown). Raises ValueError with a readable
    reason when the row cannot be used.
    """
    species = (row.get("species") or "").strip()
    island = (row.get("island") or "").strip()
    if not species or not island:
        raise ValueError("missing species or island")

    raw_mass = row.get("body_mass_g")
    if _is_missing(raw_mass):
        raise ValueError("missing body_mass_g")
    try:
        mass_g = float(raw_mass)
    except ValueError:
        raise ValueError(f"invalid body_mass_g {raw_mass!r}") from None
    if not math.isfinite(mass_g) or mass_g <= 0:
        raise ValueError(f"body_mass_g must be positive, got {raw_mass!r}")

    sex = None if _is_missing(row.get("sex")) else row["sex"].strip().lower()
    return {
        "species": species,
        "island": island,
        "sex": sex,
        "body_mass_kg": mass_g / GRAMS_PER_KG,
    }


def summarize(records: list[dict]) -> list[dict]:
    """Group records by (species, island); return count and mean mass in kg."""
    groups: dict[tuple[str, str], list[float]] = {}
    for rec in records:
        groups.setdefault((rec["species"], rec["island"]), []).append(rec["body_mass_kg"])
    return [
        {
            "species": species,
            "island": island,
            "count": len(masses),
            "avg_body_mass_kg": round(sum(masses) / len(masses), 3),
        }
        for (species, island), masses in sorted(groups.items())
    ]


def transform(rows: list[dict]) -> TransformResult:
    """Deduplicate, validate/convert, and summarize the extracted rows."""
    unique_rows, removed = remove_duplicates(rows)

    records: list[dict] = []
    rejected: list[tuple[int, str]] = []
    for number, row in enumerate(unique_rows, start=1):
        try:
            records.append(clean_row(row))
        except ValueError as err:
            rejected.append((number, str(err)))
            logger.warning("Rejected row %d: %s", number, err)

    return TransformResult(
        summary=summarize(records),
        duplicates_removed=removed,
        rejected=rejected,
        valid_records=len(records),
    )


# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
def load(summary: list[dict], output_dir: str | Path) -> Path:
    """Write the summary to `<output_dir>/penguin_summary.csv` and return its path."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / OUTPUT_FILENAME
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in summary:
            writer.writerow({**row, "avg_body_mass_kg": f"{row['avg_body_mass_kg']:.3f}"})
    return out_path


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def run_pipeline(input_path: str | Path, output_dir: str | Path) -> dict:
    """Run extract -> transform -> load and return run metrics."""
    start = time.perf_counter()
    rows = extract(input_path)
    result = transform(rows)
    out_path = load(result.summary, output_dir)
    metrics = {
        "records_read": len(rows),
        "duplicates_removed": result.duplicates_removed,
        "records_rejected": len(result.rejected),
        "records_valid": result.valid_records,
        "groups_written": len(result.summary),
        "output_file": str(out_path),
        "elapsed_seconds": round(time.perf_counter() - start, 3),
    }
    logger.info("Run metrics: %s", metrics)
    return metrics


def main() -> int:
    """Command-line entry point; returns a process exit code."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    input_path = os.environ.get("INPUT_PATH", DEFAULT_INPUT)
    output_dir = os.environ.get("OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    try:
        run_pipeline(input_path, output_dir)
    except (FileNotFoundError, ValueError) as err:
        logger.error("Pipeline failed: %s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
