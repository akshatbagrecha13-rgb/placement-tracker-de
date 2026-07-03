"""
transform.py
------------
TRANSFORM layer of the ETL pipeline.

Cleans and reshapes the raw extracted data into warehouse-ready
dimension and fact tables:

  Cleaning rules applied:
    - students: drop exact duplicates, standardize branch casing,
                fill missing cgpa with the branch median (documented
                assumption -- flagged via a data-quality check, not
                silently hidden)
    - applications: join to students + drives to compute is_eligible
                    (cgpa >= drive's min eligibility) and attach the
                    package_offered for convenience in the fact table
"""

import pandas as pd
import numpy as np


def transform_students(students_raw: pd.DataFrame) -> pd.DataFrame:
    df = students_raw.copy()

    # 1. Drop exact duplicate rows (ERP export issue)
    df = df.drop_duplicates(subset="student_id", keep="first")

    # 2. Standardize branch casing
    df["branch"] = df["branch"].str.strip().str.upper()

    # 3. Coerce cgpa to numeric, fill missing with branch median
    df["cgpa"] = pd.to_numeric(df["cgpa"], errors="coerce")
    df["cgpa"] = df.groupby("branch")["cgpa"].transform(
        lambda s: s.fillna(s.median())
    )
    df["cgpa"] = df["cgpa"].round(2)

    return df[["student_id", "name", "branch", "cgpa", "batch_year", "email"]]


def transform_companies(companies_raw: pd.DataFrame) -> pd.DataFrame:
    df = companies_raw.copy()
    df["name"] = df["name"].str.strip()
    return df


def transform_drives(drives_raw: pd.DataFrame) -> pd.DataFrame:
    df = drives_raw.copy()
    df["package_offered_lpa"] = df["package_offered_lpa"].round(2)
    return df


def transform_applications(
    applications_raw: pd.DataFrame,
    students_clean: pd.DataFrame,
    drives_clean: pd.DataFrame,
) -> pd.DataFrame:
    df = applications_raw.copy()

    # Join to get student cgpa and drive eligibility + company_id + package
    df = df.merge(
        students_clean[["student_id", "cgpa"]], on="student_id", how="left"
    )
    df = df.merge(
        drives_clean[["drive_id", "company_id", "min_cgpa_eligibility", "package_offered_lpa"]],
        on="drive_id",
        how="left",
    )

    df["is_eligible"] = (df["cgpa"] >= df["min_cgpa_eligibility"]).astype(int)

    # Drop rows referencing student/drive ids that don't exist (referential integrity)
    df = df.dropna(subset=["student_id", "drive_id", "company_id"])

    fact_cols = [
        "application_id", "student_id", "drive_id", "company_id",
        "application_date", "status", "is_eligible", "package_offered_lpa",
    ]
    return df[fact_cols]


def transform_all(raw: dict) -> dict:
    students_clean = transform_students(raw["students"])
    companies_clean = transform_companies(raw["companies"])
    drives_clean = transform_drives(raw["drives"])
    applications_clean = transform_applications(
        raw["applications"], students_clean, drives_clean
    )
    return {
        "dim_student": students_clean,
        "dim_company": companies_clean,
        "dim_drive": drives_clean,
        "fact_applications": applications_clean,
    }


if __name__ == "__main__":
    from extract import extract_all

    raw = extract_all()
    clean = transform_all(raw)
    for name, df in clean.items():
        print(f"{name}: {df.shape[0]} rows")
        print(df.head(3), "\n")
