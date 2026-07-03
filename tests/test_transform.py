"""
test_transform.py
------------------
Basic unit tests for the transform layer. Run with:
    python -m pytest tests/ -v
(from the project root, with scripts/etl on the path)
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent / "scripts" / "etl"))

from transform import transform_students, transform_applications


def test_transform_students_dedupes():
    raw = pd.DataFrame({
        "student_id": [1, 1, 2],
        "name": ["A", "A", "B"],
        "branch": ["cse", "cse", "ECE"],
        "cgpa": [8.0, 8.0, None],
        "batch_year": [2025, 2025, 2025],
        "email": ["a@x.com", "a@x.com", "b@x.com"],
    })
    clean = transform_students(raw)
    assert len(clean) == 2, "Duplicate student_id should be removed"


def test_transform_students_fills_missing_cgpa():
    raw = pd.DataFrame({
        "student_id": [1, 2, 3],
        "name": ["A", "B", "C"],
        "branch": ["CSE", "CSE", "CSE"],
        "cgpa": [8.0, None, 6.0],
        "batch_year": [2025, 2025, 2025],
        "email": ["a@x.com", "b@x.com", "c@x.com"],
    })
    clean = transform_students(raw)
    assert clean["cgpa"].isnull().sum() == 0, "No missing cgpa values should remain"


def test_transform_students_standardizes_branch_casing():
    raw = pd.DataFrame({
        "student_id": [1],
        "name": ["A"],
        "branch": ["cse"],
        "cgpa": [8.0],
        "batch_year": [2025],
        "email": ["a@x.com"],
    })
    clean = transform_students(raw)
    assert clean.iloc[0]["branch"] == "CSE"


def test_transform_applications_marks_eligibility_correctly():
    students = pd.DataFrame({
        "student_id": [1, 2],
        "cgpa": [9.0, 5.0],
    })
    drives = pd.DataFrame({
        "drive_id": [10],
        "company_id": [100],
        "min_cgpa_eligibility": [7.0],
        "package_offered_lpa": [12.0],
    })
    applications_raw = pd.DataFrame({
        "application_id": [1, 2],
        "student_id": [1, 2],
        "drive_id": [10, 10],
        "application_date": ["2025-07-01", "2025-07-01"],
        "status": ["Applied", "Applied"],
    })
    result = transform_applications(applications_raw, students, drives)
    eligibility = dict(zip(result["student_id"], result["is_eligible"]))
    assert eligibility[1] == 1, "Student with cgpa 9.0 should be eligible for min 7.0"
    assert eligibility[2] == 0, "Student with cgpa 5.0 should NOT be eligible for min 7.0"


if __name__ == "__main__":
    test_transform_students_dedupes()
    test_transform_students_fills_missing_cgpa()
    test_transform_students_standardizes_branch_casing()
    test_transform_applications_marks_eligibility_correctly()
    print("All tests passed.")
