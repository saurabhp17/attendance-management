-- ============================================
-- Attendance Management System - Views
-- Views for dashboard consumption
-- ============================================

USE attendance_management;

-- -----------------------------------------------
-- View 1: Student Attendance Summary
-- -----------------------------------------------
CREATE OR REPLACE VIEW v_student_attendance_summary AS
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    d.dept_full_name,
    s.section,
    COUNT(*) AS total_days,
    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_days,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days,
    SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_days,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY s.student_id, student_name, d.dept_name, d.dept_full_name, s.section;


-- -----------------------------------------------
-- View 2: Monthly Department Summary
-- -----------------------------------------------
CREATE OR REPLACE VIEW v_monthly_department_summary AS
SELECT
    DATE_FORMAT(a.attendance_date, '%Y-%m') AS month,
    MONTHNAME(a.attendance_date) AS month_name,
    d.dept_name,
    COUNT(DISTINCT s.student_id) AS student_count,
    COUNT(*) AS total_records,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS avg_attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY month, month_name, d.dept_name;


-- -----------------------------------------------
-- View 3: Daily Attendance Overview
-- -----------------------------------------------
CREATE OR REPLACE VIEW v_daily_attendance AS
SELECT
    attendance_date,
    DAYNAME(attendance_date) AS day_name,
    COUNT(*) AS total_students,
    SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
    SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
    SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count,
    ROUND(
        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_rate
FROM attendance
GROUP BY attendance_date, day_name;


-- -----------------------------------------------
-- View 4: At-Risk Students (< 75% attendance)
-- -----------------------------------------------
CREATE OR REPLACE VIEW v_at_risk_students AS
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    s.section,
    COUNT(*) AS total_days,
    SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_days,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY s.student_id, student_name, d.dept_name, s.section
HAVING attendance_pct < 75
ORDER BY attendance_pct ASC;
