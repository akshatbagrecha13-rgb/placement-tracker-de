-- ============================================================
-- Placement Tracker: Analytics Queries
-- Run against data/warehouse/placement_dw.db
-- e.g. sqlite3 data/warehouse/placement_dw.db < analytics/insights_queries.sql
-- ============================================================

-- 1. Placement rate by branch (% of unique students in that branch who got Selected)
SELECT
    s.branch,
    COUNT(DISTINCT s.student_id) AS total_students,
    COUNT(DISTINCT CASE WHEN f.status = 'Selected' THEN f.student_id END) AS placed_students,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN f.status = 'Selected' THEN f.student_id END)
          / COUNT(DISTINCT s.student_id), 2) AS placement_rate_pct
FROM dim_student s
LEFT JOIN fact_applications f ON s.student_id = f.student_id
GROUP BY s.branch
ORDER BY placement_rate_pct DESC;

-- 2. Top recruiting companies by number of students selected
SELECT
    c.name AS company,
    COUNT(*) AS students_selected,
    ROUND(AVG(f.package_offered_lpa), 2) AS avg_package_lpa
FROM fact_applications f
JOIN dim_company c ON f.company_id = c.company_id
WHERE f.status = 'Selected'
GROUP BY c.name
ORDER BY students_selected DESC
LIMIT 10;

-- 3. Application funnel (conversion at each stage)
SELECT
    status,
    COUNT(*) AS count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_applications), 2) AS pct_of_total
FROM fact_applications
GROUP BY status
ORDER BY count DESC;

-- 4. Average package offered by sector
SELECT
    c.sector,
    ROUND(AVG(f.package_offered_lpa), 2) AS avg_package_lpa,
    COUNT(*) AS selected_count
FROM fact_applications f
JOIN dim_company c ON f.company_id = c.company_id
WHERE f.status = 'Selected'
GROUP BY c.sector
ORDER BY avg_package_lpa DESC;

-- 5. Students who applied but were never eligible (data quality / counselling signal)
SELECT
    s.student_id, s.name, s.branch, s.cgpa, COUNT(*) AS ineligible_applications
FROM fact_applications f
JOIN dim_student s ON f.student_id = s.student_id
WHERE f.is_eligible = 0
GROUP BY s.student_id
ORDER BY ineligible_applications DESC
LIMIT 15;

-- 6. Yet-to-be-placed students (batch 2026, zero "Selected" status)
SELECT s.student_id, s.name, s.branch, s.cgpa
FROM dim_student s
WHERE s.batch_year = 2026
  AND s.student_id NOT IN (
      SELECT student_id FROM fact_applications WHERE status = 'Selected'
  )
ORDER BY s.cgpa DESC;

-- 7. Highest package offered per branch
SELECT
    s.branch,
    MAX(f.package_offered_lpa) AS highest_package_lpa
FROM fact_applications f
JOIN dim_student s ON f.student_id = s.student_id
WHERE f.status = 'Selected'
GROUP BY s.branch
ORDER BY highest_package_lpa DESC;
