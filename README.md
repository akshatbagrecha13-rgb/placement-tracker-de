# Placement Tracker — Data Engineering Project

An end-to-end data engineering pipeline that ingests, cleans, and warehouses
college placement data (students, companies, drives, applications), then
serves analytics on top. Built to practice core DE concepts hands-on:
**Extract → Transform → Load, star-schema modeling, data quality checks,
and Airflow orchestration.**

## Why this project

Every college placement cell deals with messy data — student CGPA typos,
duplicate ERP exports, inconsistent branch names — sitting in scattered
CSVs. This project simulates exactly that, then builds a proper pipeline
that turns it into a clean, query-able warehouse that answers real
questions: *What's our placement rate by branch? Which companies recruit
the most? Which students haven't been placed yet?*

## Architecture

```
 RAW SOURCES (CSV)          ETL PIPELINE               WAREHOUSE (SQLite)         ANALYTICS
┌────────────────┐    ┌─────────────────────┐    ┌──────────────────────┐   ┌───────────────┐
│ students.csv    │    │ extract.py           │    │ dim_student           │   │ Placement %   │
│ companies.csv   │───>│ transform.py  ──────>│───>│ dim_company           │──>│ by branch     │
│ drives.csv      │    │ load.py              │    │ dim_drive             │   │ Top recruiters│
│ applications.csv│    │ data_quality.py      │    │ fact_applications     │   │ Funnel, etc.  │
└────────────────┘    └─────────────────────┘    └──────────────────────┘   └───────────────┘
                              ▲
                    orchestrated daily by
                       Airflow DAG
```

**Star schema** (`scripts/etl/schema.sql`):
- `dim_student`, `dim_company`, `dim_drive` — dimension tables
- `fact_applications` — one row per application, grain fine enough to
  support both the placement funnel and final placement outcomes

## Project structure

```
placement-tracker-de/
├── data/
│   ├── raw/                    # simulated source CSVs (generated)
│   └── warehouse/              # SQLite warehouse (generated)
├── scripts/
│   ├── generate_raw_data.py    # fabricates realistic, messy raw data
│   ├── run_pipeline.py         # runs ETL end-to-end without Airflow
│   └── etl/
│       ├── schema.sql          # star schema DDL
│       ├── extract.py          # reads raw CSVs
│       ├── transform.py        # cleans + joins into dim/fact tables
│       ├── load.py             # loads into SQLite warehouse
│       └── data_quality.py     # post-load QA checks
├── dags/
│   └── placement_tracker_dag.py  # Airflow DAG (daily schedule)
├── analytics/
│   └── insights_queries.sql    # 7 ready-to-run analytical queries
├── tests/
│   └── test_transform.py       # unit tests for transform logic
└── requirements.txt
```

## Quickstart (no Airflow needed)

```bash
cd placement-tracker-de
pip install -r requirements.txt   # or just: pip install pandas

# 1. Generate simulated raw source data
python scripts/generate_raw_data.py

# 2. Run the full ETL pipeline (extract -> transform -> load -> QA checks)
python scripts/run_pipeline.py

# 3. Explore the warehouse
sqlite3 data/warehouse/placement_dw.db < analytics/insights_queries.sql

# 4. Run unit tests
python -m pytest tests/ -v
```

## Running with Airflow (the real orchestration path)

```bash
pip install apache-airflow
export AIRFLOW_HOME=~/airflow
airflow db init
airflow users create --username admin --password admin --firstname A --lastname B --role Admin --email a@b.com

# Point Airflow at this project's dags/ folder, e.g.:
ln -s $(pwd)/dags/placement_tracker_dag.py $AIRFLOW_HOME/dags/

airflow standalone
# open http://localhost:8080, find "placement_tracker_pipeline", trigger it
```

The DAG (`extract_students/companies/drives/applications` in parallel →
`transform` → `load` → `data_quality_check` → `notify`) calls the exact
same Python functions as `run_pipeline.py`. Airflow only adds scheduling,
retries, and observability on top — the business logic never changes.
This separation (logic in `scripts/etl/`, orchestration in `dags/`) is
what makes the pipeline unit-testable without Airflow running at all.

## Data cleaning rules applied in `transform.py`

| Issue in raw data | Fix applied |
|---|---|
| Duplicate `student_id` rows (ERP export glitch) | Dropped, keep first |
| Inconsistent branch casing (`cse` vs `CSE`) | Standardized to uppercase |
| Missing CGPA values | Filled with the branch's median CGPA |
| Orphan applications referencing missing students/drives | Dropped (referential integrity) |
| Eligibility not pre-computed | Derived `is_eligible` by joining student CGPA against drive's minimum requirement |

## Data quality checks (`data_quality.py`)

Run automatically after every load; the pipeline **fails loudly** (raises
`AssertionError`) if any check fails — exactly the behavior you want in
production, where the DAG should stop rather than let bad data reach
dashboards:

1. No duplicate `student_id` in `dim_student`
2. No NULL `cgpa` after transform
3. No `fact_applications` rows pointing to a non-existent student
4. No `fact_applications` rows pointing to a non-existent company
5. `status` values are all from the known set (Applied/Shortlisted/Interviewed/Selected/Rejected)

## Sample analytics answers (from `analytics/insights_queries.sql`)

- Placement rate by branch
- Top recruiting companies + their average package
- Application funnel conversion (Applied → Shortlisted → ... → Selected)
- Average package by sector
- Students who keep applying to drives they're not eligible for
- Students not yet placed
- Highest package offered per branch

## Extending this project

- Swap SQLite for Postgres: change the connection string in `load.py`
  (everything else — schema, extract, transform — stays identical)
- Add a `dbt` layer on top of the warehouse for SQL-based transformations
- Add a BI layer (Metabase / Superset) pointed at the warehouse
- Add incremental loads (only new applications since last run) instead
  of full reload each time
- Containerize with Docker Compose (Airflow + Postgres) for a fully
  production-like local setup
