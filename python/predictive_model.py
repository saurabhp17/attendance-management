"""
Attendance Management System - Predictive Analysis
Predicts which students are likely to fall below 75% attendance.
Uses both rule-based and ML approaches.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def load_data():
    """Load attendance and student data."""
    attendance = pd.read_csv('data/raw/attendance.csv')
    students = pd.read_csv('data/raw/students.csv')
    departments = pd.read_csv('data/raw/departments.csv')

    attendance['attendance_date'] = pd.to_datetime(attendance['attendance_date'])
    attendance['is_present'] = attendance['status'].isin(['Present', 'Late']).astype(int)

    df = attendance.merge(
        students[['student_id', 'first_name', 'last_name', 'dept_id', 'section']],
        on='student_id'
    ).merge(
        departments[['dept_id', 'dept_name']],
        on='dept_id'
    )
    df['name'] = df['first_name'] + ' ' + df['last_name']
    return df


def prepare_features(df, cutoff_date):
    """
    Compute per-student features using data up to cutoff_date.
    These features help predict future attendance behavior.
    """
    data = df[df['attendance_date'] <= cutoff_date].copy()
    last_2_weeks = cutoff_date - timedelta(days=14)

    features = []
    for sid in data['student_id'].unique():
        student_data = data[data['student_id'] == sid].sort_values('attendance_date')

        if len(student_data) == 0:
            continue

        overall_pct = student_data['is_present'].mean() * 100

        # Recent trend (last 2 weeks)
        recent = student_data[student_data['attendance_date'] >= last_2_weeks]
        recent_pct = recent['is_present'].mean() * 100 if len(recent) > 0 else overall_pct

        # Weekly attendance trend (slope)
        student_data = student_data.copy()
        student_data['week'] = student_data['attendance_date'].dt.isocalendar().week.astype(int)
        weekly = student_data.groupby('week')['is_present'].mean()
        if len(weekly) >= 2:
            x = np.arange(len(weekly))
            slope = np.polyfit(x, weekly.values, 1)[0]
        else:
            slope = 0.0

        # Max consecutive absences
        absences = student_data['is_present'].values
        max_consec = 0
        current_streak = 0
        for val in absences:
            if val == 0:
                current_streak += 1
                max_consec = max(max_consec, current_streak)
            else:
                current_streak = 0

        # Monday attendance
        monday_data = student_data[student_data['attendance_date'].dt.dayofweek == 0]
        monday_pct = monday_data['is_present'].mean() * 100 if len(monday_data) > 0 else overall_pct

        # Late ratio
        present_or_late = student_data[student_data['status'].isin(['Present', 'Late'])]
        late_count = (student_data['status'] == 'Late').sum()
        late_ratio = late_count / len(present_or_late) * 100 if len(present_or_late) > 0 else 0

        name = student_data['name'].iloc[0]
        dept = student_data['dept_name'].iloc[0] if 'dept_name' in student_data.columns else ''

        features.append({
            'student_id': sid,
            'name': name,
            'dept_name': dept,
            'overall_pct': round(overall_pct, 2),
            'recent_2w_pct': round(recent_pct, 2),
            'trend_slope': round(slope, 4),
            'max_consecutive_absent': max_consec,
            'monday_pct': round(monday_pct, 2),
            'late_ratio': round(late_ratio, 2),
            'total_days': len(student_data),
            'absent_days': (student_data['is_present'] == 0).sum(),
        })

    return pd.DataFrame(features)


def rule_based_prediction(features_df):
    """
    Flag students as at-risk using simple rules.
    Rules:
    - Current attendance < 75%
    - Current attendance < 80% AND negative trend
    - Recent 2-week attendance < 60%
    - Max consecutive absences >= 5
    """
    results = features_df.copy()
    results['risk_flag'] = False
    results['risk_reasons'] = ''

    for idx, row in results.iterrows():
        reasons = []

        if row['overall_pct'] < 75:
            reasons.append(f"Attendance below 75% ({row['overall_pct']:.1f}%)")

        if row['overall_pct'] < 80 and row['trend_slope'] < -0.01:
            reasons.append(f"Below 80% with declining trend (slope: {row['trend_slope']:.4f})")

        if row['recent_2w_pct'] < 60:
            reasons.append(f"Recent 2-week attendance very low ({row['recent_2w_pct']:.1f}%)")

        if row['max_consecutive_absent'] >= 5:
            reasons.append(f"Had {row['max_consecutive_absent']} consecutive absent days")

        if reasons:
            results.at[idx, 'risk_flag'] = True
            results.at[idx, 'risk_reasons'] = '; '.join(reasons)

    return results


def ml_prediction(features_df, df):
    """
    ML-based prediction using scikit-learn.
    Train on first 4 months, predict final attendance status.
    """
    try:
        from sklearn.tree import DecisionTreeClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import cross_val_score
        from sklearn.metrics import classification_report, confusion_matrix
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        print("scikit-learn not installed. Skipping ML prediction.")
        return None

    # Compute actual final status (label)
    final_status = df.groupby('student_id')['is_present'].mean().reset_index()
    final_status.columns = ['student_id', 'final_pct']
    final_status['is_below_75'] = (final_status['final_pct'] * 100 < 75).astype(int)

    # Merge features with labels
    ml_data = features_df.merge(final_status[['student_id', 'is_below_75']], on='student_id')

    feature_cols = ['overall_pct', 'recent_2w_pct', 'trend_slope',
                    'max_consecutive_absent', 'monday_pct', 'late_ratio']

    X = ml_data[feature_cols].values
    y = ml_data['is_below_75'].values

    if len(np.unique(y)) < 2:
        print("Only one class present in labels. Skipping ML.")
        return None

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Decision Tree
    dt = DecisionTreeClassifier(max_depth=4, random_state=42)
    dt_scores = cross_val_score(dt, X_scaled, y, cv=min(5, len(y)), scoring='accuracy')

    # Logistic Regression
    lr = LogisticRegression(random_state=42, max_iter=1000)
    lr_scores = cross_val_score(lr, X_scaled, y, cv=min(5, len(y)), scoring='accuracy')

    # Train final models on all data
    dt.fit(X_scaled, y)
    lr.fit(X_scaled, y)

    print("=" * 50)
    print("ML MODEL RESULTS")
    print("=" * 50)
    print(f"\nDecision Tree (depth=4):")
    print(f"  Cross-val Accuracy: {dt_scores.mean():.3f} (+/- {dt_scores.std():.3f})")
    print(f"\nLogistic Regression:")
    print(f"  Cross-val Accuracy: {lr_scores.mean():.3f} (+/- {lr_scores.std():.3f})")

    # Feature importance (Decision Tree)
    print(f"\nFeature Importance (Decision Tree):")
    importances = pd.Series(dt.feature_importances_, index=feature_cols).sort_values(ascending=False)
    for feat, imp in importances.items():
        bar = '#' * int(imp * 40)
        print(f"  {feat:25s} {imp:.3f} {bar}")

    # Predictions
    ml_data['dt_prediction'] = dt.predict(X_scaled)
    ml_data['lr_prediction'] = lr.predict(X_scaled)

    return ml_data


def generate_report(rule_results, ml_results=None):
    """Generate and save at-risk students report."""
    at_risk = rule_results[rule_results['risk_flag']].copy()
    at_risk = at_risk.sort_values('overall_pct')

    print("\n" + "=" * 70)
    print("AT-RISK STUDENTS REPORT (Rule-Based)")
    print("=" * 70)
    print(f"Total at-risk students: {len(at_risk)} out of {len(rule_results)}")
    print()

    for _, row in at_risk.iterrows():
        print(f"  {row['student_id']} | {row['name']:25s} | {row['dept_name']:5s} | "
              f"Attendance: {row['overall_pct']:.1f}%")
        print(f"    Reasons: {row['risk_reasons']}")
        print()

    # Save report
    output_cols = ['student_id', 'name', 'dept_name', 'overall_pct', 'recent_2w_pct',
                   'trend_slope', 'max_consecutive_absent', 'risk_flag', 'risk_reasons']
    at_risk[output_cols].to_csv('data/processed/at_risk_students.csv', index=False)
    print(f"Saved: data/processed/at_risk_students.csv ({len(at_risk)} students)")

    # Save full features
    rule_results.to_csv('data/processed/student_features.csv', index=False)
    print(f"Saved: data/processed/student_features.csv ({len(rule_results)} students)")


def main():
    print("Loading data...")
    df = load_data()

    # Use data up to end of January as "cutoff" (predict Feb-Mar)
    cutoff_date = pd.Timestamp('2026-01-31')
    print(f"Feature cutoff date: {cutoff_date.date()}")
    print(f"Predicting attendance status for full period based on early trends\n")

    print("Computing features...")
    features = prepare_features(df, cutoff_date)

    print("Running rule-based prediction...")
    rule_results = rule_based_prediction(features)

    print("Running ML prediction...")
    ml_results = ml_prediction(features, df)

    generate_report(rule_results, ml_results)


if __name__ == '__main__':
    main()
