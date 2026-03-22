"""
Attendance Management System - Data Generator
Generates realistic student attendance data for 50 students across 4 departments
over 6 months (Oct 2025 - Mar 2026).
"""

import argparse
import random
from datetime import datetime, date, time, timedelta

import numpy as np
import pandas as pd
from faker import Faker

# Reproducibility
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker('en_IN')
Faker.seed(SEED)

# Constants
START_DATE = date(2025, 10, 1)
END_DATE = date(2026, 3, 31)

DEPARTMENTS = [
    {'dept_id': 1, 'dept_name': 'CS', 'dept_full_name': 'Computer Science & Engineering', 'hod_name': fake.name()},
    {'dept_id': 2, 'dept_name': 'ECE', 'dept_full_name': 'Electronics & Communication Engineering', 'hod_name': fake.name()},
    {'dept_id': 3, 'dept_name': 'ME', 'dept_full_name': 'Mechanical Engineering', 'hod_name': fake.name()},
    {'dept_id': 4, 'dept_name': 'Civil', 'dept_full_name': 'Civil Engineering', 'hod_name': fake.name()},
]

DEPT_STUDENT_COUNTS = {1: 15, 2: 13, 3: 12, 4: 10}  # Total = 50

HOLIDAYS = [
    date(2025, 10, 2),   # Gandhi Jayanti
    date(2025, 10, 20),  # Diwali week
    date(2025, 10, 21),
    date(2025, 10, 22),
    date(2025, 10, 23),
    date(2025, 10, 24),
    date(2025, 11, 1),   # Kannada Rajyotsava / state holiday
    date(2025, 11, 5),   # Diwali (actual)
    date(2025, 12, 25),  # Christmas
    date(2026, 1, 1),    # New Year
    date(2026, 1, 26),   # Republic Day
    date(2026, 3, 14),   # Holi
    date(2026, 3, 30),   # College foundation day (custom)
    date(2026, 3, 31),   # Last day - no class
]

# Exam periods: higher attendance
EXAM_PERIODS = [
    (date(2025, 12, 15), date(2025, 12, 26)),  # End-sem Dec
    (date(2026, 3, 16), date(2026, 3, 28)),     # End-sem Mar
]

# Student profiles: (min_attendance_rate, max_attendance_rate)
PROFILES = {
    'regular': (0.85, 0.95),
    'moderate': (0.70, 0.80),
    'at_risk': (0.50, 0.70),
    'chronic_absentee': (0.25, 0.50),
}

# Distribution of profiles
PROFILE_DISTRIBUTION = {
    'regular': 0.60,
    'moderate': 0.20,
    'at_risk': 0.12,
    'chronic_absentee': 0.08,
}

# Students who will have a "sudden drop" mid-semester (for anomaly detection)
SUDDEN_DROP_COUNT = 3


def generate_departments():
    """Generate departments DataFrame."""
    return pd.DataFrame(DEPARTMENTS)


def generate_students(n=50):
    """Generate n students with realistic Indian names."""
    students = []
    student_id = 1

    for dept_id, count in DEPT_STUDENT_COUNTS.items():
        for _ in range(count):
            sid = f"STU{student_id:03d}"
            first = fake.first_name()
            last = fake.last_name()
            section = 'A' if random.random() < 0.5 else 'B'
            email = f"{first.lower()}.{last.lower()}{student_id}@college.edu.in"
            students.append({
                'student_id': sid,
                'first_name': first,
                'last_name': last,
                'email': email,
                'dept_id': dept_id,
                'section': section,
                'enrollment_year': 2024,
            })
            student_id += 1

    return pd.DataFrame(students)


def assign_profiles(students_df):
    """Assign behavioral profiles to students."""
    profiles = {}
    student_ids = students_df['student_id'].tolist()
    random.shuffle(student_ids)

    idx = 0
    for profile, fraction in PROFILE_DISTRIBUTION.items():
        count = max(1, round(len(student_ids) * fraction))
        for _ in range(count):
            if idx < len(student_ids):
                profiles[student_ids[idx]] = profile
                idx += 1

    # Assign remaining to 'regular'
    while idx < len(student_ids):
        profiles[student_ids[idx]] = 'regular'
        idx += 1

    return profiles


def get_working_days():
    """Get all working days (Mon-Fri, excluding holidays) in the date range."""
    days = []
    current = START_DATE
    while current <= END_DATE:
        if current.weekday() < 5 and current not in HOLIDAYS:
            days.append(current)
        current += timedelta(days=1)
    return days


def is_exam_period(d):
    """Check if a date falls in an exam period."""
    for start, end in EXAM_PERIODS:
        if start <= d <= end:
            return True
    return False


def generate_check_in_time(status):
    """Generate a realistic check-in timestamp."""
    if status == 'Absent':
        return None

    if status == 'Late':
        # Late: 09:16 to 10:30
        hour = 9 if random.random() < 0.6 else 10
        if hour == 9:
            minute = random.randint(16, 59)
        else:
            minute = random.randint(0, 30)
    else:
        # Present: 08:30 to 09:15
        hour = 8 if random.random() < 0.4 else 9
        if hour == 8:
            minute = random.randint(30, 59)
        else:
            minute = random.randint(0, 15)

    second = random.randint(0, 59)
    return time(hour, minute, second)


def generate_attendance(students_df, profiles):
    """Generate attendance records for all students across all working days."""
    working_days = get_working_days()
    records = []
    attendance_id = 1

    # Select students for sudden drop
    student_ids = students_df['student_id'].tolist()
    # Pick from regular/moderate students for sudden drop (more dramatic)
    regular_students = [sid for sid, p in profiles.items() if p in ('regular', 'moderate')]
    sudden_drop_students = random.sample(regular_students, min(SUDDEN_DROP_COUNT, len(regular_students)))
    # Sudden drop period: Jan 15 - Feb 15
    drop_start = date(2026, 1, 15)
    drop_end = date(2026, 2, 15)

    for _, student in students_df.iterrows():
        sid = student['student_id']
        profile = profiles[sid]
        min_rate, max_rate = PROFILES[profile]
        base_rate = random.uniform(min_rate, max_rate)

        for d in working_days:
            rate = base_rate

            # Exam period boost
            if is_exam_period(d):
                rate = min(0.98, rate + 0.12)

            # Monday effect (slightly lower)
            if d.weekday() == 0:
                rate -= 0.05

            # Friday effect (slightly lower)
            if d.weekday() == 4:
                rate -= 0.03

            # Sudden drop for selected students
            if sid in sudden_drop_students and drop_start <= d <= drop_end:
                rate = max(0.10, rate - 0.40)

            # Determine status
            roll = random.random()
            if roll < rate:
                # Present or Late
                if random.random() < 0.08:  # 8% chance of being late
                    status = 'Late'
                else:
                    status = 'Present'
            else:
                status = 'Absent'

            check_in = generate_check_in_time(status)
            source = 'biometric' if random.random() < 0.30 else 'manual'

            records.append({
                'attendance_id': attendance_id,
                'student_id': sid,
                'attendance_date': d,
                'status': status,
                'check_in_time': check_in,
                'attendance_source': source,
            })
            attendance_id += 1

    df = pd.DataFrame(records)

    # Add derived columns
    df['day_of_week'] = df['attendance_date'].apply(lambda x: x.strftime('%A'))
    df['month'] = df['attendance_date'].apply(lambda x: x.strftime('%B'))
    df['month_num'] = df['attendance_date'].apply(lambda x: x.month)
    df['year'] = df['attendance_date'].apply(lambda x: x.year)
    df['week_number'] = df['attendance_date'].apply(lambda x: x.isocalendar()[1])
    df['is_exam_period'] = df['attendance_date'].apply(is_exam_period)

    return df


def export_to_csv(students_df, departments_df, attendance_df, output_dir):
    """Export all DataFrames to CSV."""
    students_df.to_csv(f"{output_dir}/students.csv", index=False)
    departments_df.to_csv(f"{output_dir}/departments.csv", index=False)
    attendance_df.to_csv(f"{output_dir}/attendance.csv", index=False)
    print(f"Exported CSVs to {output_dir}/")
    print(f"  - students.csv: {len(students_df)} rows")
    print(f"  - departments.csv: {len(departments_df)} rows")
    print(f"  - attendance.csv: {len(attendance_df)} rows")


def insert_into_mysql(students_df, departments_df, attendance_df):
    """Insert data into MySQL database."""
    try:
        import mysql.connector

        config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'attendance_management',
        }

        conn = mysql.connector.connect(
            host=config['host'],
            user=config['user'],
            password=config['password'],
        )
        cursor = conn.cursor()

        # Create database
        cursor.execute("CREATE DATABASE IF NOT EXISTS attendance_management")
        cursor.execute("USE attendance_management")

        # Read and execute schema
        with open('sql/01_schema.sql', 'r') as f:
            schema_sql = f.read()
        for statement in schema_sql.split(';'):
            stmt = statement.strip()
            if stmt and not stmt.upper().startswith(('CREATE DATABASE', 'USE ')):
                try:
                    cursor.execute(stmt)
                except mysql.connector.Error:
                    pass  # Table may already exist

        # Insert departments
        for _, row in departments_df.iterrows():
            cursor.execute(
                "INSERT IGNORE INTO departments (dept_id, dept_name, dept_full_name, hod_name) VALUES (%s, %s, %s, %s)",
                (int(row['dept_id']), row['dept_name'], row['dept_full_name'], row['hod_name'])
            )

        # Insert students
        for _, row in students_df.iterrows():
            cursor.execute(
                "INSERT IGNORE INTO students (student_id, first_name, last_name, email, dept_id, section, enrollment_year) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (row['student_id'], row['first_name'], row['last_name'], row['email'],
                 int(row['dept_id']), row['section'], int(row['enrollment_year']))
            )

        # Insert attendance in batches
        batch_size = 500
        att_records = attendance_df[['student_id', 'attendance_date', 'status', 'check_in_time', 'attendance_source']].values.tolist()
        for i in range(0, len(att_records), batch_size):
            batch = att_records[i:i + batch_size]
            cursor.executemany(
                "INSERT IGNORE INTO attendance (student_id, attendance_date, status, check_in_time, attendance_source) "
                "VALUES (%s, %s, %s, %s, %s)",
                batch
            )

        conn.commit()
        print(f"Inserted data into MySQL: {len(attendance_df)} attendance records")
        cursor.close()
        conn.close()

    except ImportError:
        print("mysql-connector-python not installed. Skipping MySQL insert.")
    except Exception as e:
        print(f"MySQL insert failed: {e}")


def print_summary(students_df, attendance_df, profiles):
    """Print dataset summary statistics."""
    print("\n" + "=" * 60)
    print("DATASET SUMMARY")
    print("=" * 60)
    print(f"Total students: {len(students_df)}")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Total attendance records: {len(attendance_df)}")
    print(f"Working days: {attendance_df['attendance_date'].nunique()}")

    print("\nDepartment distribution:")
    for dept_id, count in DEPT_STUDENT_COUNTS.items():
        dept_name = [d['dept_name'] for d in DEPARTMENTS if d['dept_id'] == dept_id][0]
        print(f"  {dept_name}: {count} students")

    print("\nProfile distribution:")
    profile_counts = {}
    for p in profiles.values():
        profile_counts[p] = profile_counts.get(p, 0) + 1
    for profile, count in profile_counts.items():
        print(f"  {profile}: {count} students")

    print("\nOverall attendance:")
    status_counts = attendance_df['status'].value_counts()
    total = len(attendance_df)
    for status, count in status_counts.items():
        print(f"  {status}: {count} ({count/total*100:.1f}%)")

    present_rate = (status_counts.get('Present', 0) + status_counts.get('Late', 0)) / total * 100
    print(f"\nEffective attendance rate: {present_rate:.1f}%")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Generate attendance data')
    parser.add_argument('--skip-mysql', action='store_true', help='Skip MySQL insertion')
    args = parser.parse_args()

    print("Generating attendance data...")

    # Generate data
    departments_df = generate_departments()
    students_df = generate_students()
    profiles = assign_profiles(students_df)
    attendance_df = generate_attendance(students_df, profiles)

    # Export
    output_dir = 'data/raw'
    export_to_csv(students_df, departments_df, attendance_df, output_dir)

    # MySQL
    if not args.skip_mysql:
        insert_into_mysql(students_df, departments_df, attendance_df)
    else:
        print("Skipping MySQL insertion (--skip-mysql flag set)")

    # Summary
    print_summary(students_df, attendance_df, profiles)

    # Save profiles for reference
    profiles_df = pd.DataFrame([
        {'student_id': sid, 'profile': profile}
        for sid, profile in profiles.items()
    ])
    profiles_df.to_csv(f"{output_dir}/student_profiles.csv", index=False)
    print(f"Saved student profiles to {output_dir}/student_profiles.csv")


if __name__ == '__main__':
    main()
