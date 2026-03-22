# Entity-Relationship Diagram

## Attendance Management System - Database Design

```mermaid
erDiagram
    DEPARTMENTS {
        INT dept_id PK
        VARCHAR dept_name UK
        VARCHAR dept_full_name
        VARCHAR hod_name
    }

    STUDENTS {
        VARCHAR student_id PK
        VARCHAR first_name
        VARCHAR last_name
        VARCHAR email UK
        INT dept_id FK
        CHAR section
        YEAR enrollment_year
    }

    ATTENDANCE {
        INT attendance_id PK
        VARCHAR student_id FK
        DATE attendance_date
        ENUM status
        TIME check_in_time
        ENUM attendance_source
    }

    DEPARTMENTS ||--o{ STUDENTS : "has"
    STUDENTS ||--o{ ATTENDANCE : "records"
```

## Relationships

| Relationship | Type | Description |
|---|---|---|
| Departments -> Students | One-to-Many | Each department has multiple students |
| Students -> Attendance | One-to-Many | Each student has multiple attendance records |

## Constraints

- **UNIQUE(student_id, attendance_date)**: One attendance record per student per day
- **FOREIGN KEY (dept_id)**: Students must belong to a valid department
- **FOREIGN KEY (student_id)**: Attendance records must reference a valid student
- **ENUM (status)**: Only 'Present', 'Absent', 'Late' allowed
- **ENUM (attendance_source)**: Only 'manual', 'biometric' allowed
