"""
extract.py
----------
EXTRACT layer of the ETL pipeline.

Reads raw CSV files (simulating pulls from source systems: student ERP,
company portal, drives app, application tracker) into pandas DataFrames.
Kept deliberately "dumb" -- extract should not clean or transform data,
only pull it into a common in-memory representation. That keeps the
pipeline's stages testable and swappable (e.g. swap CSV -> API -> S3
later without touching transform/load).
"""

import pandas as pd
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "raw"


def extract_students() -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / "students.csv")


def extract_companies() -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / "companies.csv")


def extract_drives() -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / "drives.csv")


def extract_applications() -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / "applications.csv")


def extract_all() -> dict:
    """Convenience function used by the Airflow DAG / pipeline runner."""
    return {
        "students": extract_students(),
        "companies": extract_companies(),
        "drives": extract_drives(),
        "applications": extract_applications(),
    }


if __name__ == "__main__":
    data = extract_all()
    for name, df in data.items():
        print(f"{name}: {df.shape[0]} rows, {df.shape[1]} cols")
