-- ============================================
-- Attendance Management System - Database Schema
-- Database: MySQL 8.0+
-- ============================================

CREATE DATABASE IF NOT EXISTS attendance_management;
USE attendance_management;

-- Department table
CREATE TABLE IF NOT EXISTS departments (
    dept_id INT PRIMARY KEY AUTO_INCREMENT,
    dept_name VARCHAR(10) NOT NULL UNIQUE,
    dept_full_name VARCHAR(100) NOT NULL,
    hod_name VARCHAR(100)
) ENGINE=InnoDB;

-- Students table
CREATE TABLE IF NOT EXISTS students (
    student_id VARCHAR(10) PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    dept_id INT NOT NULL,
    section CHAR(1) NOT NULL,
    enrollment_year YEAR NOT NULL,
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Attendance table
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INT PRIMARY KEY AUTO_INCREMENT,
    student_id VARCHAR(10) NOT NULL,
    attendance_date DATE NOT NULL,
    status ENUM('Present', 'Absent', 'Late') NOT NULL,
    check_in_time TIME DEFAULT NULL,
    attendance_source ENUM('manual', 'biometric') DEFAULT 'manual',
    FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    UNIQUE KEY uk_student_date (student_id, attendance_date),
    INDEX idx_date (attendance_date),
    INDEX idx_status (status),
    INDEX idx_student_date (student_id, attendance_date)
) ENGINE=InnoDB;
