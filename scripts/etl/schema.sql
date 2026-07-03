-- ============================================================
-- Placement Tracker Warehouse Schema (Star Schema)
-- ============================================================
-- dim_student, dim_company, dim_drive are dimension tables.
-- fact_applications is the fact table (one row per application),
-- grained at the application level, so it supports both
-- "applications funnel" analysis and "placements" analysis
-- (placements = fact_applications WHERE status = 'Selected').
-- ============================================================

DROP TABLE IF EXISTS fact_applications;
DROP TABLE IF EXISTS dim_student;
DROP TABLE IF EXISTS dim_company;
DROP TABLE IF EXISTS dim_drive;

CREATE TABLE dim_student (
    student_id      INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    branch          TEXT NOT NULL,
    cgpa            REAL,
    batch_year      INTEGER,
    email           TEXT
);

CREATE TABLE dim_company (
    company_id      INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    sector          TEXT,
    min_cgpa_requirement REAL,
    max_package_lpa REAL
);

CREATE TABLE dim_drive (
    drive_id            INTEGER PRIMARY KEY,
    company_id          INTEGER NOT NULL,
    drive_date          TEXT,
    role                TEXT,
    package_offered_lpa REAL,
    min_cgpa_eligibility REAL,
    FOREIGN KEY (company_id) REFERENCES dim_company(company_id)
);

CREATE TABLE fact_applications (
    application_id      INTEGER PRIMARY KEY,
    student_id           INTEGER NOT NULL,
    drive_id              INTEGER NOT NULL,
    company_id            INTEGER NOT NULL,
    application_date      TEXT,
    status                TEXT NOT NULL,     -- Applied / Shortlisted / Interviewed / Selected / Rejected
    is_eligible           INTEGER,           -- 1 if student cgpa met drive's min eligibility, else 0
    package_offered_lpa   REAL,
    FOREIGN KEY (student_id) REFERENCES dim_student(student_id),
    FOREIGN KEY (drive_id) REFERENCES dim_drive(drive_id),
    FOREIGN KEY (company_id) REFERENCES dim_company(company_id)
);

CREATE INDEX idx_fact_status ON fact_applications(status);
CREATE INDEX idx_fact_student ON fact_applications(student_id);
CREATE INDEX idx_fact_company ON fact_applications(company_id);
