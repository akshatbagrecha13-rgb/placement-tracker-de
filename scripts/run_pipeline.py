"""
run_pipeline.py
----------------
Runs the full ETL pipeline end-to-end without needing Airflow installed.
Useful for local development/testing. The Airflow DAG in dags/ calls
these exact same functions, just wrapped in PythonOperators with
scheduling, retries, and monitoring on top.

Usage:
    python scripts/run_pipeline.py
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent / "etl"))

from extract import extract_all
from transform import transform_all
from load import load_all
from data_quality import run_checks


def main():
    print("STEP 1/4: Extracting raw data...")
    raw = extract_all()

    print("STEP 2/4: Transforming data...")
    clean = transform_all(raw)

    print("STEP 3/4: Loading into warehouse...")
    load_all(clean)

    print("STEP 4/4: Running data quality checks...")
    run_checks()

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
