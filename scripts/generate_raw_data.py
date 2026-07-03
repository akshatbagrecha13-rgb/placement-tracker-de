"""
generate_raw_data.py
---------------------
Simulates the RAW / SOURCE layer of a college Placement Tracker system.

In a real placement cell, this data would come from:
- Student ERP system  -> students.csv
- Companies portal     -> companies.csv
- Placement drives app -> drives.csv
- Application tracking -> applications.csv

This script fabricates realistic-looking data (with some intentional
messiness: duplicates, nulls, inconsistent casing) so the ETL pipeline
has real problems to solve, just like production data.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BRANCHES = ["CSE", "IT", "ECE", "EEE", "MECH", "CIVIL"]
FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Kabir", "Ananya", "Diya",
               "Isha", "Meera", "Riya", "Arjun", "Sai", "Kavya", "Neha", "Rohan",
               "Priya", "Karan", "Tanvi", "Yash", "Sneha"]
LAST_NAMES = ["Sharma", "Verma", "Iyer", "Gupta", "Reddy", "Nair", "Patel",
              "Mehta", "Joshi", "Singh", "Kulkarni", "Rao", "Das", "Chatterjee"]

COMPANIES = [
    ("TCS", "IT Services", 3.5, 8.0),
    ("Infosys", "IT Services", 3.6, 9.0),
    ("Wipro", "IT Services", 3.5, 8.5),
    ("Google", "Product", 10.0, 45.0),
    ("Microsoft", "Product", 9.5, 42.0),
    ("Amazon", "Product/E-commerce", 8.0, 35.0),
    ("Deloitte", "Consulting", 5.0, 12.0),
    ("Accenture", "Consulting", 4.0, 9.5),
    ("Flipkart", "E-commerce", 7.0, 24.0),
    ("Zoho", "Product", 6.0, 15.0),
    ("Cognizant", "IT Services", 3.5, 8.0),
    ("Goldman Sachs", "Finance", 8.5, 30.0),
]


def generate_students(n=300):
    rows = []
    for i in range(1, n + 1):
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        branch = random.choice(BRANCHES)
        cgpa = round(random.uniform(5.5, 9.9), 2)
        batch_year = random.choice([2024, 2025, 2026])
        # Inject messiness: occasional missing cgpa, inconsistent branch casing
        if random.random() < 0.03:
            cgpa = ""
        if random.random() < 0.05:
            branch = branch.lower()
        rows.append([i, name, branch, cgpa, batch_year, f"student{i}@college.edu"])

    # inject a duplicate row (common ERP export issue)
    rows.append(rows[10])
    return rows


def generate_companies():
    rows = []
    for i, (name, sector, min_cgpa, max_pkg) in enumerate(COMPANIES, start=1):
        rows.append([i, name, sector, min_cgpa, max_pkg])
    return rows


def generate_drives(companies, n=40):
    rows = []
    start_date = date(2025, 7, 1)
    for i in range(1, n + 1):
        company = random.choice(companies)
        company_id = company[0]
        min_cgpa = company[3]
        drive_date = start_date + timedelta(days=random.randint(0, 300))
        role = random.choice(["Software Engineer", "Data Analyst", "SDE-1",
                               "Business Analyst", "Associate Consultant",
                               "Data Engineer", "QA Engineer"])
        package_offered = round(random.uniform(min_cgpa and company[4] * 0.5, company[4]), 2)
        rows.append([i, company_id, str(drive_date), role, package_offered, min_cgpa])
    return rows


def generate_applications(students, drives, n=1200):
    rows = []
    statuses = ["Applied", "Shortlisted", "Interviewed", "Selected", "Rejected"]
    weights = [0.15, 0.25, 0.25, 0.15, 0.20]
    for i in range(1, n + 1):
        student = random.choice(students)
        drive = random.choice(drives)
        status = random.choices(statuses, weights=weights, k=1)[0]
        app_date = drive[2]  # applied around drive date
        rows.append([i, student[0], drive[0], app_date, status])
    return rows


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows -> {path}")


if __name__ == "__main__":
    students = generate_students()
    companies = generate_companies()
    drives = generate_drives(companies)
    applications = generate_applications(students, drives)

    write_csv(RAW_DIR / "students.csv",
              ["student_id", "name", "branch", "cgpa", "batch_year", "email"],
              students)
    write_csv(RAW_DIR / "companies.csv",
              ["company_id", "name", "sector", "min_cgpa_requirement", "max_package_lpa"],
              companies)
    write_csv(RAW_DIR / "drives.csv",
              ["drive_id", "company_id", "drive_date", "role", "package_offered_lpa", "min_cgpa_eligibility"],
              drives)
    write_csv(RAW_DIR / "applications.csv",
              ["application_id", "student_id", "drive_id", "application_date", "status"],
              applications)

    print("\nRaw data generation complete.")
