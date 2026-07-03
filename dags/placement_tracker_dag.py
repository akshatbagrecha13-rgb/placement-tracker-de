"""
placement_tracker_dag.py
-------------------------
Airflow DAG that orchestrates the Placement Tracker ETL pipeline daily.

Task graph:

    extract_students ─┐
    extract_companies ─┤
    extract_drives ────┼──> transform ──> load ──> data_quality_check ──> notify
    extract_applications ┘

To run this locally with Airflow:

    1. pip install apache-airflow
    2. export AIRFLOW_HOME=~/airflow
    3. airflow db init
    4. copy this whole project folder so that PROJECT_ROOT below resolves,
       and symlink/copy this file into $AIRFLOW_HOME/dags/
    5. airflow standalone
    6. open http://localhost:8080 and trigger the "placement_tracker_pipeline" DAG

Each task calls the SAME extract/transform/load/data_quality functions
used by scripts/run_pipeline.py -- Airflow only adds scheduling, retries,
parallel execution, and observability on top of plain Python functions.
This separation (business logic in scripts/etl/, orchestration in dags/)
is standard practice: it lets you unit-test the pipeline without Airflow
running at all.
"""

from datetime import datetime, timedelta
import sys
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

# Make the "etl" package importable from within the DAG file
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT / "scripts"))

from etl.extract import extract_students, extract_companies, extract_drives, extract_applications
from etl.transform import transform_all
from etl.load import load_all
from etl.data_quality import run_checks

default_args = {
    "owner": "placement_cell",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}


def _extract_students(**context):
    context["ti"].xcom_push(key="students", value=extract_students().to_json())


def _extract_companies(**context):
    context["ti"].xcom_push(key="companies", value=extract_companies().to_json())


def _extract_drives(**context):
    context["ti"].xcom_push(key="drives", value=extract_drives().to_json())


def _extract_applications(**context):
    context["ti"].xcom_push(key="applications", value=extract_applications().to_json())


def _transform(**context):
    import pandas as pd
    ti = context["ti"]
    raw = {
        "students": pd.read_json(ti.xcom_pull(key="students", task_ids="extract_students")),
        "companies": pd.read_json(ti.xcom_pull(key="companies", task_ids="extract_companies")),
        "drives": pd.read_json(ti.xcom_pull(key="drives", task_ids="extract_drives")),
        "applications": pd.read_json(ti.xcom_pull(key="applications", task_ids="extract_applications")),
    }
    clean = transform_all(raw)
    for name, df in clean.items():
        ti.xcom_push(key=name, value=df.to_json())


def _load(**context):
    import pandas as pd
    ti = context["ti"]
    clean = {
        name: pd.read_json(ti.xcom_pull(key=name, task_ids="transform"))
        for name in ["dim_student", "dim_company", "dim_drive", "fact_applications"]
    }
    load_all(clean)


def _data_quality_check(**context):
    run_checks()


def _notify(**context):
    print("Placement Tracker pipeline finished successfully. Warehouse is up to date.")


with DAG(
    dag_id="placement_tracker_pipeline",
    description="Extract-Transform-Load pipeline for the college Placement Tracker",
    default_args=default_args,
    schedule_interval="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["placement-tracker", "etl", "learning-project"],
) as dag:

    extract_students_task = PythonOperator(
        task_id="extract_students", python_callable=_extract_students,
    )
    extract_companies_task = PythonOperator(
        task_id="extract_companies", python_callable=_extract_companies,
    )
    extract_drives_task = PythonOperator(
        task_id="extract_drives", python_callable=_extract_drives,
    )
    extract_applications_task = PythonOperator(
        task_id="extract_applications", python_callable=_extract_applications,
    )

    transform_task = PythonOperator(
        task_id="transform", python_callable=_transform,
    )

    load_task = PythonOperator(
        task_id="load", python_callable=_load,
    )

    dq_check_task = PythonOperator(
        task_id="data_quality_check", python_callable=_data_quality_check,
    )

    notify_task = PythonOperator(
        task_id="notify", python_callable=_notify,
    )

    [extract_students_task, extract_companies_task,
     extract_drives_task, extract_applications_task] >> transform_task
    transform_task >> load_task >> dq_check_task >> notify_task
