# Palmer Penguins Containerized ETL Pipeline
Mia Kang (sdq6nt)

## Purpose
This pipeline reads a Palmer Penguins CSV file, cleans the data, and saves the avg body mass & count in kilograms for each island and species. Each stage in the ETL pipeline runs in a Docker container. 

## Data source
- Palmer Penguins dataset: Horst AM, Hill AP, Gorman KB (2020), `palmerpenguins` R package, https://allisonhorst.github.io/palmerpenguins/ (CC0 data; originally collected by Dr. Kristen Gorman, Palmer Station LTER).
- Code: written for this course project, MIT license (see `LICENSE`).

## Architecture
![Architecture Diagram](/assets/architecture.svg)

| Stage | Function | Responsibility |
|---|---|---|
| Extract | `extract()` | read CSV & verify required columns exist |
| Transform | `transform()` | remove duplicate rows; reject rows with missing & invalid `body_mass_g`; convert grams -> kg; lower-case `sex`; group by species + island and average |
| Load | `load()` | write `penguin_summary.csv` to the mounted output folder |

## Build
```bash
docker build -t penguin-etl .
```

## Run
macOS:
```bash
docker run --rm -v "$(pwd)/data:/app/data:ro" -v "$(pwd)/output:/app/output" penguin-etl
```

## Tests
```bash
docker run --rm penguin-etl python -m pytest -v
```
| Required Case | Test |
|---|---|
| Extraction | `test_extract_reads_all_sample_rows_with_expected_fields()` |
| Transformation | `test_transform_converts_grams_to_kg_and_averages_by_group()`, `test_clean_row_converts_mass_and_normalizes_sex()` |
| Invalid/Missing Data | `test_missing_and_invalid_mass_rows_are_rejected_with_reasons()`, `test_non_positive_mass_is_rejected()`, `test_missing_required_column_raises_clear_error(tmp_path)` |
| Loading | `test_load_writes_expected_columns_and_values(tmp_path)` |
| Complete | `test_full_pipeline_on_sample_matches_expected_output(tmp_path)` |

## Configuration
Optional environment variables (see `.env.example`). Defaults are set in the Dockerfile.

| Variable | Default in Docker | Meaning |
|---|---|---|
| `INPUT_PATH` | `/app/data/penguins_sample.csv` | CSV to process |
| `OUTPUT_DIR` | `/app/output` | Where the summary is written |

Mount it and pass to run on own: `-e INPUT_PATH=/app/data/<file>.csv`.

## Output
The result persists on the host at **`output/penguin_summary.csv`**. Expected result for the sample:

```csv
species,island,count,avg_body_mass_kg
Adelie,Biscoe,2,3.500
Adelie,Torgersen,5,3.580
Chinstrap,Dream,2,3.700
Gentoo,Biscoe,3,4.883
```


