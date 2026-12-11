FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    INPUT_PATH=/app/data/penguins_sample.csv \
    OUTPUT_DIR=/app/output

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY penguin_etl/ penguin_etl/
COPY tests/ tests/
COPY data/ data/
COPY expected/ expected/
COPY pytest.ini .

# Default: run the full ETL pipeline. Override the command to run the tests.
CMD ["python", "-m", "penguin_etl"]
