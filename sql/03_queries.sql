-- ============================================
-- Attendance Management System - Analytical Queries
-- ============================================

USE attendance_management;

-- -----------------------------------------------
-- 1. Daily Attendance Count
-- Count of Present, Absent, Late for each date
-- -----------------------------------------------
SELECT
    attendance_date,
    SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
    SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
    SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count,
    COUNT(*) AS total_students,
    ROUND(SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS attendance_rate
FROM attendance
GROUP BY attendance_date
ORDER BY attendance_date;


-- -----------------------------------------------
-- 2. Monthly Attendance % Per Student
-- -----------------------------------------------
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    DATE_FORMAT(a.attendance_date, '%Y-%m') AS month,
    COUNT(*) AS total_days,
    SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_days,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY s.student_id, student_name, d.dept_name, month
ORDER BY s.student_id, month;


-- -----------------------------------------------
-- 3. Students with Low Attendance (< 75% overall)
-- -----------------------------------------------
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    s.section,
    COUNT(*) AS total_days,
    SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_days,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY s.student_id, student_name, d.dept_name, s.section
HAVING attendance_pct < 75
ORDER BY attendance_pct ASC;


-- -----------------------------------------------
-- 4. Department-wise Attendance Summary
-- -----------------------------------------------
SELECT
    d.dept_name,
    d.dept_full_name,
    COUNT(DISTINCT s.student_id) AS total_students,
    COUNT(*) AS total_records,
    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
    SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_count,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY d.dept_name, d.dept_full_name
ORDER BY attendance_pct DESC;


-- -----------------------------------------------
-- 5. Day-of-Week Attendance Analysis
-- -----------------------------------------------
SELECT
    DAYNAME(attendance_date) AS day_name,
    DAYOFWEEK(attendance_date) AS day_num,
    COUNT(*) AS total_records,
    SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_count,
    ROUND(
        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_rate
FROM attendance
GROUP BY day_name, day_num
ORDER BY day_num;


-- -----------------------------------------------
-- 6. Top 10 Most Absent Students
-- -----------------------------------------------
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    s.section,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days,
    COUNT(*) AS total_days,
    ROUND(
        SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS absent_pct
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY s.student_id, student_name, d.dept_name, s.section
ORDER BY absent_days DESC
LIMIT 10;


-- -----------------------------------------------
-- 7. Month-over-Month Attendance Trend
-- -----------------------------------------------
SELECT
    DATE_FORMAT(attendance_date, '%Y-%m') AS month,
    COUNT(*) AS total_records,
    SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_count,
    ROUND(
        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_rate,
    ROUND(
        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100 -
        LAG(SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100)
            OVER (ORDER BY DATE_FORMAT(attendance_date, '%Y-%m')),
        2
    ) AS change_from_prev_month
FROM attendance
GROUP BY month
ORDER BY month;


-- -----------------------------------------------
-- 8. Exam Period vs Normal Period Comparison
-- -----------------------------------------------
SELECT
    CASE
        WHEN attendance_date BETWEEN '2025-12-15' AND '2025-12-26' THEN 'Exam Period'
        WHEN attendance_date BETWEEN '2026-03-16' AND '2026-03-28' THEN 'Exam Period'
        ELSE 'Normal Period'
    END AS period_type,
    COUNT(*) AS total_records,
    SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) AS present_count,
    ROUND(
        SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_rate
FROM attendance
GROUP BY period_type;


-- -----------------------------------------------
-- 9. Late Arrivals Analysis
-- -----------------------------------------------
SELECT
    s.student_id,
    CONCAT(s.first_name, ' ', s.last_name) AS student_name,
    d.dept_name,
    COUNT(*) AS late_count,
    TIME_FORMAT(SEC_TO_TIME(AVG(TIME_TO_SEC(a.check_in_time))), '%H:%i:%s') AS avg_check_in_time,
    TIME_FORMAT(MAX(a.check_in_time), '%H:%i:%s') AS latest_check_in
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
WHERE a.status = 'Late'
GROUP BY s.student_id, student_name, d.dept_name
HAVING late_count >= 3
ORDER BY late_count DESC;


-- -----------------------------------------------
-- 10. Section-wise Comparison Within Departments
-- -----------------------------------------------
SELECT
    d.dept_name,
    s.section,
    COUNT(DISTINCT s.student_id) AS student_count,
    COUNT(*) AS total_records,
    ROUND(
        SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(*) * 100, 2
    ) AS attendance_rate,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS total_absences
FROM attendance a
JOIN students s ON a.student_id = s.student_id
JOIN departments d ON s.dept_id = d.dept_id
GROUP BY d.dept_name, s.section
ORDER BY d.dept_name, s.section;
