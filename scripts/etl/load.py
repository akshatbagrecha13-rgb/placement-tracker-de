"""
load.py
-------
LOAD layer of the ETL pipeline.

Loads cleaned dimension/fact DataFrames into the SQLite warehouse
(data/warehouse/placement_dw.db). Swapping to Postgres later only
requires changing the SQLAlchemy connection string -- the rest of
the pipeline (extract/transform) doesn't change. That's the point
of separating layers.
"""

import sqlite3
from pathlib import Path

WAREHOUSE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "warehouse"
WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = WAREHOUSE_DIR / "placement_dw.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection():
    return sqlite3.connect(DB_PATH)


def apply_schema(conn):
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())
    conn.commit()


def load_all(clean: dict):
    conn = get_connection()
    try:
        apply_schema(conn)

        clean["dim_student"].to_sql("dim_student", conn, if_exists="append", index=False)
        clean["dim_company"].to_sql("dim_company", conn, if_exists="append", index=False)
        clean["dim_drive"].to_sql("dim_drive", conn, if_exists="append", index=False)
        clean["fact_applications"].to_sql("fact_applications", conn, if_exists="append", index=False)

        conn.commit()
        print(f"Loaded warehouse tables into {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    from extract import extract_all
    from transform import transform_all

    raw = extract_all()
    clean = transform_all(raw)
    load_all(clean)
