"""Automated tests for the penguin ETL pipeline.

Fixed inputs: data/penguins_sample.csv has 15 data rows: 1 exact duplicate,
1 row with a missing body mass (NA) and 1 row with an invalid mass ("abc").
That leaves 12 valid penguins in 4 species/island groups.
"""
import csv
from pathlib import Path

import pytest

from penguin_etl.pipeline import (
    OUTPUT_COLUMNS,
    clean_row,
    extract,
    load,
    run_pipeline,
    transform,
)

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "penguins_sample.csv"
EXPECTED = ROOT / "expected" / "penguin_summary.csv"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# 1. Extraction ------------------------------------------------------------ #
def test_extract_reads_all_sample_rows_with_expected_fields():
    rows = extract(SAMPLE)
    assert len(rows) == 15
    assert rows[0]["species"] == "Adelie"
    assert rows[0]["island"] == "Torgersen"
    assert rows[0]["body_mass_g"] == "3750"
    assert {"species", "island", "body_mass_g", "sex"} <= set(rows[0])


# 2. Transformation -------------------------------------------------------- #
def test_transform_converts_grams_to_kg_and_averages_by_group():
    result = transform(extract(SAMPLE))
    by_group = {(r["species"], r["island"]): r for r in result.summary}
    assert by_group[("Adelie", "Torgersen")]["count"] == 5          # duplicate counted once
    assert by_group[("Adelie", "Torgersen")]["avg_body_mass_kg"] == 3.58
    assert by_group[("Gentoo", "Biscoe")]["avg_body_mass_kg"] == 4.883
    assert result.duplicates_removed == 1


def test_clean_row_converts_mass_and_normalizes_sex():
    record = clean_row({"species": "Adelie", "island": "Dream", "body_mass_g": "3750", "sex": " MALE "})
    assert record["body_mass_kg"] == 3.75
    assert record["sex"] == "male"


# 3. Invalid or missing data ----------------------------------------------- #
def test_missing_and_invalid_mass_rows_are_rejected_with_reasons():
    result = transform(extract(SAMPLE))
    reasons = [reason for _, reason in result.rejected]
    assert len(result.rejected) == 2
    assert "missing body_mass_g" in reasons
    assert any("invalid body_mass_g 'abc'" in r for r in reasons)
    assert result.valid_records == 12


def test_non_positive_mass_is_rejected():
    with pytest.raises(ValueError, match="must be positive"):
        clean_row({"species": "Adelie", "island": "Dream", "body_mass_g": "-5", "sex": "male"})


def test_missing_required_column_raises_clear_error(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("species,island\nAdelie,Dream\n", encoding="utf-8")
    with pytest.raises(ValueError, match="body_mass_g"):
        extract(bad)


# 4. Loading --------------------------------------------------------------- #
def test_load_writes_expected_columns_and_values(tmp_path):
    summary = [{"species": "Adelie", "island": "Dream", "count": 2, "avg_body_mass_kg": 3.5}]
    out_path = load(summary, tmp_path / "nested" / "out")
    assert out_path.name == "penguin_summary.csv"
    rows = read_csv(out_path)
    assert list(rows[0].keys()) == OUTPUT_COLUMNS
    assert rows == [{"species": "Adelie", "island": "Dream", "count": "2", "avg_body_mass_kg": "3.500"}]


# 5. Complete pipeline ----------------------------------------------------- #
def test_full_pipeline_on_sample_matches_expected_output(tmp_path):
    metrics = run_pipeline(SAMPLE, tmp_path)
    assert read_csv(tmp_path / "penguin_summary.csv") == read_csv(EXPECTED)
    assert metrics["records_read"] == 15
    assert metrics["duplicates_removed"] == 1
    assert metrics["records_rejected"] == 2
    assert metrics["groups_written"] == 4
