"""
data_quality.py
----------------
Post-load data quality checks. In a real pipeline these would feed
into an alerting system (e.g. fail the Airflow DAG, notify Slack).
Here they raise AssertionError so the Airflow task fails loudly if
a check doesn't pass, which is exactly the behaviour you want in
production: bad data should stop the pipeline, not flow downstream.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "warehouse" / "placement_dw.db"


def run_checks():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    errors = []

    # 1. No duplicate student_ids in dim_student
    cur.execute("SELECT COUNT(*) - COUNT(DISTINCT student_id) FROM dim_student")
    dup_students = cur.fetchone()[0]
    if dup_students != 0:
        errors.append(f"Found {dup_students} duplicate student_id(s) in dim_student")

    # 2. No null cgpa values remaining after transform
    cur.execute("SELECT COUNT(*) FROM dim_student WHERE cgpa IS NULL")
    null_cgpa = cur.fetchone()[0]
    if null_cgpa != 0:
        errors.append(f"Found {null_cgpa} NULL cgpa value(s) in dim_student")

    # 3. Every fact_applications.student_id must exist in dim_student
    cur.execute("""
        SELECT COUNT(*) FROM fact_applications f
        LEFT JOIN dim_student s ON f.student_id = s.student_id
        WHERE s.student_id IS NULL
    """)
    orphan_students = cur.fetchone()[0]
    if orphan_students != 0:
        errors.append(f"Found {orphan_students} fact rows with no matching dim_student")

    # 4. Every fact_applications.company_id must exist in dim_company
    cur.execute("""
        SELECT COUNT(*) FROM fact_applications f
        LEFT JOIN dim_company c ON f.company_id = c.company_id
        WHERE c.company_id IS NULL
    """)
    orphan_companies = cur.fetchone()[0]
    if orphan_companies != 0:
        errors.append(f"Found {orphan_companies} fact rows with no matching dim_company")

    # 5. status values must be from the known set
    cur.execute("SELECT DISTINCT status FROM fact_applications")
    known = {"Applied", "Shortlisted", "Interviewed", "Selected", "Rejected"}
    found = {row[0] for row in cur.fetchall()}
    unknown = found - known
    if unknown:
        errors.append(f"Found unexpected status values: {unknown}")

    conn.close()

    if errors:
        raise AssertionError("Data quality checks FAILED:\n- " + "\n- ".join(errors))

    print("All data quality checks passed.")


if __name__ == "__main__":
    run_checks()
