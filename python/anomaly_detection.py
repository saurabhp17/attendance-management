"""
Attendance Management System - Anomaly Detection
Detects irregular attendance patterns using statistical methods.
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats


def load_data():
    """Load and prepare attendance data."""
    attendance = pd.read_csv('data/raw/attendance.csv')
    students = pd.read_csv('data/raw/students.csv')
    departments = pd.read_csv('data/raw/departments.csv')

    attendance['attendance_date'] = pd.to_datetime(attendance['attendance_date'])
    attendance['is_present'] = attendance['status'].isin(['Present', 'Late']).astype(int)

    df = attendance.merge(
        students[['student_id', 'first_name', 'last_name', 'dept_id']],
        on='student_id'
    ).merge(
        departments[['dept_id', 'dept_name']],
        on='dept_id'
    )
    df['name'] = df['first_name'] + ' ' + df['last_name']
    return df


def detect_sudden_drops(df, window=10, threshold=2.0):
    """
    Detect sudden attendance drops using rolling z-scores.
    A drop is flagged when a student's rolling attendance rate
    falls significantly below their personal average.
    """
    anomalies = []

    for sid in df['student_id'].unique():
        student = df[df['student_id'] == sid].sort_values('attendance_date').copy()
        name = student['name'].iloc[0]

        if len(student) < window * 2:
            continue

        # Rolling attendance rate
        student['rolling_rate'] = student['is_present'].rolling(window=window, min_periods=window).mean()
        student = student.dropna(subset=['rolling_rate'])

        if len(student) < 3:
            continue

        overall_mean = student['is_present'].mean()
        overall_std = student['is_present'].std()

        if overall_std == 0:
            continue

        # Z-score of each rolling window
        student['z_score'] = (student['rolling_rate'] - overall_mean) / overall_std

        # Find periods where z-score is very negative (sudden drop)
        drops = student[student['z_score'] < -threshold]

        if len(drops) > 0:
            # Group consecutive drops into periods
            drops = drops.copy()
            drops['gap'] = drops['attendance_date'].diff().dt.days > 3
            drops['period'] = drops['gap'].cumsum()

            for period_id in drops['period'].unique():
                period_data = drops[drops['period'] == period_id]
                anomalies.append({
                    'student_id': sid,
                    'name': name,
                    'anomaly_type': 'Sudden Drop',
                    'period_start': period_data['attendance_date'].min().date(),
                    'period_end': period_data['attendance_date'].max().date(),
                    'drop_magnitude': round((overall_mean - period_data['rolling_rate'].min()) * 100, 1),
                    'min_z_score': round(period_data['z_score'].min(), 2),
                    'details': f"Rolling {window}-day rate dropped to "
                               f"{period_data['rolling_rate'].min()*100:.1f}% "
                               f"(normal: {overall_mean*100:.1f}%)"
                })

    return pd.DataFrame(anomalies)


def detect_timestamp_anomalies(df):
    """
    Detect unusual check-in times for present students.
    Flags timestamps outside normal range using IQR method.
    """
    present = df[df['status'].isin(['Present', 'Late'])].copy()
    present = present[present['check_in_time'].notna()]

    if len(present) == 0:
        return pd.DataFrame()

    # Convert time strings to minutes since midnight
    def time_to_minutes(t):
        try:
            parts = str(t).split(':')
            return int(parts[0]) * 60 + int(parts[1])
        except (ValueError, IndexError):
            return None

    present['minutes'] = present['check_in_time'].apply(time_to_minutes)
    present = present.dropna(subset=['minutes'])

    anomalies = []
    for sid in present['student_id'].unique():
        student = present[present['student_id'] == sid]
        name = student['name'].iloc[0]
        minutes = student['minutes']

        q1 = minutes.quantile(0.25)
        q3 = minutes.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = student[(student['minutes'] < lower) | (student['minutes'] > upper)]

        for _, row in outliers.iterrows():
            anomalies.append({
                'student_id': sid,
                'name': name,
                'anomaly_type': 'Unusual Check-in Time',
                'period_start': row['attendance_date'].date(),
                'period_end': row['attendance_date'].date(),
                'drop_magnitude': 0,
                'min_z_score': 0,
                'details': f"Check-in at {row['check_in_time']} "
                           f"(normal range: {int(lower)}min - {int(upper)}min from midnight)"
            })

    return pd.DataFrame(anomalies)


def detect_pattern_anomalies(df):
    """
    Detect students with day-specific or month-specific attendance anomalies.
    - Always absent on a specific day
    - Drastic month-over-month attendance changes
    """
    anomalies = []

    for sid in df['student_id'].unique():
        student = df[df['student_id'] == sid].copy()
        name = student['name'].iloc[0]

        # Day-specific patterns: always absent on a particular day
        student['dow'] = student['attendance_date'].dt.day_name()
        day_rates = student.groupby('dow')['is_present'].mean()
        overall_rate = student['is_present'].mean()

        for day, rate in day_rates.items():
            day_count = len(student[student['dow'] == day])
            if day_count >= 5 and rate < 0.3 and overall_rate > 0.6:
                anomalies.append({
                    'student_id': sid,
                    'name': name,
                    'anomaly_type': 'Day-Specific Absence',
                    'period_start': student['attendance_date'].min().date(),
                    'period_end': student['attendance_date'].max().date(),
                    'drop_magnitude': round((overall_rate - rate) * 100, 1),
                    'min_z_score': 0,
                    'details': f"Only {rate*100:.0f}% attendance on {day}s "
                               f"vs {overall_rate*100:.0f}% overall ({day_count} {day}s)"
                })

        # Month-over-month drastic changes
        student['month'] = student['attendance_date'].dt.to_period('M')
        monthly = student.groupby('month')['is_present'].mean()

        if len(monthly) >= 2:
            changes = monthly.diff().dropna()
            for month, change in changes.items():
                if abs(change) > 0.30:  # >30% change
                    direction = "drop" if change < 0 else "increase"
                    prev_month = monthly.index[monthly.index.get_loc(month) - 1]
                    anomalies.append({
                        'student_id': sid,
                        'name': name,
                        'anomaly_type': f'Month-over-Month {direction.title()}',
                        'period_start': month.start_time.date(),
                        'period_end': month.end_time.date(),
                        'drop_magnitude': round(abs(change) * 100, 1),
                        'min_z_score': 0,
                        'details': f"Attendance went from {monthly[prev_month]*100:.0f}% "
                                   f"({prev_month}) to {monthly[month]*100:.0f}% ({month})"
                    })

    return pd.DataFrame(anomalies)


def visualize_anomalies(anomalies_df, df, output_dir='data/processed/anomaly_plots'):
    """Create visualizations for detected anomalies."""
    os.makedirs(output_dir, exist_ok=True)

    # Get unique students with sudden drops
    drop_anomalies = anomalies_df[anomalies_df['anomaly_type'] == 'Sudden Drop']
    if len(drop_anomalies) == 0:
        print("No sudden drop anomalies to visualize.")
        return

    drop_students = drop_anomalies['student_id'].unique()[:6]  # Top 6

    fig, axes = plt.subplots(min(len(drop_students), 3), 2, figsize=(16, 4 * min(len(drop_students), 3)))
    if len(drop_students) == 1:
        axes = np.array([[axes[0], axes[1]]] if isinstance(axes, np.ndarray) else [[axes, axes]])
    axes = axes.flatten() if len(drop_students) > 1 else axes.flatten()

    for i, sid in enumerate(drop_students):
        if i >= len(axes):
            break
        ax = axes[i]
        student = df[df['student_id'] == sid].sort_values('attendance_date')
        name = student['name'].iloc[0]

        # Rolling attendance
        rolling = student.set_index('attendance_date')['is_present'].rolling(window=10, min_periods=5).mean() * 100

        ax.plot(rolling.index, rolling.values, color='steelblue', linewidth=1.5)
        ax.axhline(y=75, color='red', linestyle='--', alpha=0.5)

        # Highlight anomaly periods
        student_anomalies = drop_anomalies[drop_anomalies['student_id'] == sid]
        for _, anom in student_anomalies.iterrows():
            ax.axvspan(pd.Timestamp(anom['period_start']), pd.Timestamp(anom['period_end']),
                       alpha=0.3, color='red')

        ax.set_title(f'{name} ({sid})', fontsize=10, fontweight='bold')
        ax.set_ylabel('Attendance %')
        ax.set_ylim(0, 105)
        ax.tick_params(axis='x', rotation=45)

    # Hide unused axes
    for j in range(i + 1, len(axes)):
        axes[j].set_visible(False)

    plt.suptitle('Sudden Attendance Drops Detected', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(f'{output_dir}/sudden_drops.png', dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_dir}/sudden_drops.png")


def main():
    print("Loading data...")
    df = load_data()

    print("\n1. Detecting sudden attendance drops...")
    drops = detect_sudden_drops(df, window=10, threshold=1.5)
    print(f"   Found {len(drops)} sudden drop anomalies")

    print("\n2. Detecting timestamp anomalies...")
    timestamps = detect_timestamp_anomalies(df)
    print(f"   Found {len(timestamps)} timestamp anomalies")

    print("\n3. Detecting pattern anomalies...")
    patterns = detect_pattern_anomalies(df)
    print(f"   Found {len(patterns)} pattern anomalies")

    # Combine all anomalies
    all_anomalies = pd.concat([drops, timestamps, patterns], ignore_index=True)

    if len(all_anomalies) > 0:
        print(f"\n{'='*60}")
        print(f"TOTAL ANOMALIES DETECTED: {len(all_anomalies)}")
        print(f"{'='*60}")

        # Summary by type
        print("\nBy type:")
        for atype, count in all_anomalies['anomaly_type'].value_counts().items():
            print(f"  {atype}: {count}")

        # Show top anomalies
        print("\nTop anomalies (sudden drops):")
        if len(drops) > 0:
            for _, row in drops.sort_values('drop_magnitude', ascending=False).head(10).iterrows():
                print(f"  {row['student_id']} | {row['name']:25s} | "
                      f"{row['period_start']} to {row['period_end']} | "
                      f"Drop: {row['drop_magnitude']}%")

        # Save
        all_anomalies.to_csv('data/processed/anomalies.csv', index=False)
        print(f"\nSaved: data/processed/anomalies.csv ({len(all_anomalies)} anomalies)")

        # Visualize
        print("\nGenerating anomaly visualizations...")
        visualize_anomalies(all_anomalies, df)
    else:
        print("\nNo anomalies detected.")


if __name__ == '__main__':
    main()
