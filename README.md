# Palmer Penguins Containerized ETL Pipeline

Data Project 1, Fall 2026.

## Purpose
Reads a penguins CSV, cleans it, and saves the **average body mass in kilograms for each species and island**, along with the number of penguins in each group. The whole pipeline runs in one Docker container.

## Data source and credits
- Palmer Penguins dataset: Horst AM, Hill AP, Gorman KB (2020), `palmerpenguins` R package, https://allisonhorst.github.io/palmerpenguins/ (CC0 data; originally collected by Dr. Kristen Gorman, Palmer Station LTER).
- `data/penguins_sample.csv` is a small **fixed 15-row sample** in the same column layout as the full dataset. Two rows were deliberately edited/added for testing: a duplicate row and a row with an invalid body mass (`abc`); another row has `NA` values, as in the original.
- Code: written for this course project, MIT license (see `LICENSE`).

## Architecture
![Architecture diagram](assets/architecture.svg)

| Stage | Function | Responsibility |
|---|---|---|
| Extract | `extract()` | Read the CSV; verify required columns exist |
| Transform | `transform()` | Remove duplicate rows; reject rows with missing/invalid/non-positive `body_mass_g`; convert grams to kg; lower-case `sex`; group by species + island and average |
| Load | `load()` | Write `penguin_summary.csv` to the mounted output folder |

## Requirements
Only Docker. No Python dependencies are needed on the host.

## Build
```bash
docker build -t penguin-etl .
```

## Run the pipeline (sample data)
macOS / Linux / Git Bash:
```bash
docker run --rm -v "$(pwd)/data:/app/data:ro" -v "$(pwd)/output:/app/output" penguin-etl
```
Windows PowerShell:
```powershell
docker run --rm -v "${PWD}/data:/app/data:ro" -v "${PWD}/output:/app/output" penguin-etl
```

## Run the tests
```bash
docker run --rm penguin-etl python -m pytest -v
```
Exits with a non-zero status if any test fails.

## Output
The result persists on the host at **`output/penguin_summary.csv`**. Expected result for the sample (also in `expected/penguin_summary.csv`):

```csv
species,island,count,avg_body_mass_kg
Adelie,Biscoe,2,3.500
Adelie,Torgersen,5,3.580
Chinstrap,Dream,2,3.700
Gentoo,Biscoe,3,4.883
```
Of 15 input rows, 1 duplicate is removed and 2 are rejected (missing mass, invalid mass), leaving 12 penguins. The container log reports these run metrics: records read, duplicates removed, rejected, valid, groups written, and elapsed seconds.

## Configuration
Optional environment variables (see `.env.example`). Defaults are set in the Dockerfile.

| Variable | Default in Docker | Meaning |
|---|---|---|
| `INPUT_PATH` | `/app/data/penguins_sample.csv` | CSV to process |
| `OUTPUT_DIR` | `/app/output` | Where the summary is written |

To run on your own file: mount it and pass `-e INPUT_PATH=/app/data/<file>.csv`.

## Project layout
```
penguin_etl/pipeline.py   extract / transform / load + entry point
tests/test_pipeline.py    pytest test cases
data/                     sample input
expected/                 expected output for the sample
assets/architecture.svg   architecture diagram
Dockerfile, requirements.txt
```
