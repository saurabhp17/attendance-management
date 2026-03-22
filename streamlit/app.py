"""
Attendance Management System - Streamlit Dashboard
Interactive dashboard for exploring student attendance data.
"""

import subprocess
import sys

# Auto-install missing packages
for pkg in ['pandas', 'numpy', 'plotly', 'streamlit', 'matplotlib']:
    try:
        __import__(pkg)
    except ImportError:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--break-system-packages', pkg])

import os
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Set page config
st.set_page_config(
    page_title="Attendance Management System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')


@st.cache_data
def load_data():
    """Load all data files."""
    attendance = pd.read_csv(os.path.join(RAW_DIR, 'attendance.csv'))
    students = pd.read_csv(os.path.join(RAW_DIR, 'students.csv'))
    departments = pd.read_csv(os.path.join(RAW_DIR, 'departments.csv'))

    attendance['attendance_date'] = pd.to_datetime(attendance['attendance_date'])
    attendance['is_present'] = attendance['status'].isin(['Present', 'Late']).astype(int)

    # Master DataFrame
    df = attendance.merge(
        students[['student_id', 'first_name', 'last_name', 'dept_id', 'section']],
        on='student_id'
    ).merge(
        departments[['dept_id', 'dept_name', 'dept_full_name']],
        on='dept_id'
    )
    df['name'] = df['first_name'] + ' ' + df['last_name']
    df['month_name'] = df['attendance_date'].dt.strftime('%B')

    # Load processed data
    at_risk = None
    anomalies = None
    at_risk_path = os.path.join(PROCESSED_DIR, 'at_risk_students.csv')
    anomalies_path = os.path.join(PROCESSED_DIR, 'anomalies.csv')

    if os.path.exists(at_risk_path):
        at_risk = pd.read_csv(at_risk_path)
    if os.path.exists(anomalies_path):
        anomalies = pd.read_csv(anomalies_path)

    return df, students, departments, at_risk, anomalies


def apply_filters(df):
    """Sidebar filters."""
    st.sidebar.header("Filters")

    months_order = ['October', 'November', 'December', 'January', 'February', 'March']
    available_months = [m for m in months_order if m in df['month_name'].unique()]
    selected_months = st.sidebar.multiselect("Month", available_months, default=available_months)

    departments = sorted(df['dept_name'].unique())
    selected_depts = st.sidebar.multiselect("Department", departments, default=departments)

    sections = ['All'] + sorted(df['section'].unique().tolist())
    selected_section = st.sidebar.selectbox("Section", sections)

    search = st.sidebar.text_input("Search Student", "")

    # Apply filters
    filtered = df[
        (df['month_name'].isin(selected_months)) &
        (df['dept_name'].isin(selected_depts))
    ]

    if selected_section != 'All':
        filtered = filtered[filtered['section'] == selected_section]

    if search:
        filtered = filtered[filtered['name'].str.contains(search, case=False, na=False)]

    return filtered


def tab_overview(df):
    """Overview tab with KPIs and trends."""
    st.header("Overview")

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    total_students = df['student_id'].nunique()
    overall_pct = df['is_present'].mean() * 100
    below_75 = df.groupby('student_id')['is_present'].mean()
    below_75_count = (below_75 < 0.75).sum()
    working_days = df['attendance_date'].nunique()

    col1.metric("Total Students", total_students)
    col2.metric("Attendance Rate", f"{overall_pct:.1f}%")
    col3.metric("Below 75%", below_75_count)
    col4.metric("Working Days", working_days)

    st.divider()

    # Daily attendance trend
    daily = df.groupby('attendance_date')['is_present'].mean().reset_index()
    daily.columns = ['Date', 'Rate']
    daily['Rate'] = daily['Rate'] * 100
    daily['7-Day Avg'] = daily['Rate'].rolling(7, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily['Date'], y=daily['Rate'],
                             mode='lines', name='Daily Rate',
                             line=dict(color='lightsteelblue', width=1), opacity=0.5))
    fig.add_trace(go.Scatter(x=daily['Date'], y=daily['7-Day Avg'],
                             mode='lines', name='7-Day Avg',
                             line=dict(color='navy', width=2.5)))
    fig.add_hline(y=75, line_dash="dash", line_color="red", annotation_text="75% Threshold")
    fig.update_layout(title='Daily Attendance Trend', yaxis_title='Attendance %',
                      height=400, template='plotly_white')
    st.plotly_chart(fig, use_container_width=True)

    # Monthly comparison
    months_order = ['October', 'November', 'December', 'January', 'February', 'March']
    monthly = df.groupby('month_name')['is_present'].mean().reset_index()
    monthly.columns = ['Month', 'Rate']
    monthly['Rate'] = monthly['Rate'] * 100
    monthly['Month'] = pd.Categorical(monthly['Month'], categories=months_order, ordered=True)
    monthly = monthly.sort_values('Month')

    fig2 = px.bar(monthly, x='Month', y='Rate', color='Rate',
                  color_continuous_scale='RdYlGn', range_color=[60, 100],
                  title='Monthly Attendance %')
    fig2.add_hline(y=75, line_dash="dash", line_color="red")
    fig2.update_layout(height=400, template='plotly_white')
    st.plotly_chart(fig2, use_container_width=True)


def tab_department(df):
    """Department analysis tab."""
    st.header("Department Analysis")

    # Department comparison
    dept_stats = df.groupby('dept_name').agg(
        students=('student_id', 'nunique'),
        attendance_rate=('is_present', 'mean'),
        total_records=('is_present', 'count'),
    ).reset_index()
    dept_stats['attendance_rate'] = dept_stats['attendance_rate'] * 100

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(dept_stats, x='dept_name', y='attendance_rate',
                     color='attendance_rate', color_continuous_scale='RdYlGn',
                     range_color=[60, 100], title='Department-wise Attendance %',
                     labels={'dept_name': 'Department', 'attendance_rate': 'Attendance %'})
        fig.add_hline(y=75, line_dash="dash", line_color="red")
        fig.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Section comparison
        section_stats = df.groupby(['dept_name', 'section'])['is_present'].mean().reset_index()
        section_stats['is_present'] = section_stats['is_present'] * 100
        fig2 = px.bar(section_stats, x='dept_name', y='is_present', color='section',
                      barmode='group', title='Section Comparison',
                      labels={'dept_name': 'Department', 'is_present': 'Attendance %',
                              'section': 'Section'})
        fig2.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig2, use_container_width=True)

    # Heatmap: Department x Month
    months_order = ['October', 'November', 'December', 'January', 'February', 'March']
    heatmap_data = df.groupby(['dept_name', 'month_name'])['is_present'].mean().reset_index()
    heatmap_data['is_present'] = heatmap_data['is_present'] * 100
    heatmap_pivot = heatmap_data.pivot(index='dept_name', columns='month_name', values='is_present')
    heatmap_pivot = heatmap_pivot.reindex(columns=[m for m in months_order if m in heatmap_pivot.columns])

    fig3 = px.imshow(heatmap_pivot, color_continuous_scale='RdYlGn',
                     range_color=[50, 100], title='Department x Month Attendance Heatmap',
                     labels={'color': 'Attendance %'},
                     aspect='auto')
    fig3.update_layout(height=350, template='plotly_white')
    st.plotly_chart(fig3, use_container_width=True)


def tab_student_detail(df):
    """Individual student detail tab."""
    st.header("Student Detail")

    student_list = df.groupby(['student_id', 'name', 'dept_name', 'section'])['is_present'].mean().reset_index()
    student_list['attendance_pct'] = student_list['is_present'] * 100
    student_list = student_list.sort_values('name')

    selected = st.selectbox(
        "Select Student",
        student_list['student_id'].tolist(),
        format_func=lambda x: f"{x} - {student_list[student_list['student_id']==x]['name'].values[0]} "
                              f"({student_list[student_list['student_id']==x]['dept_name'].values[0]})"
    )

    if selected:
        info = student_list[student_list['student_id'] == selected].iloc[0]
        student_data = df[df['student_id'] == selected].copy()

        # Profile card
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Name", info['name'])
        col2.metric("Department", info['dept_name'])
        col3.metric("Section", info['section'])
        pct = info['attendance_pct']
        col4.metric("Attendance", f"{pct:.1f}%",
                     delta="At Risk" if pct < 75 else "Good",
                     delta_color="inverse" if pct < 75 else "normal")

        st.divider()

        # Personal attendance timeline
        daily = student_data.groupby('attendance_date')['is_present'].mean().reset_index()
        daily.columns = ['Date', 'Present']
        daily['Rolling'] = daily['Present'].rolling(10, min_periods=1).mean() * 100

        fig = go.Figure()
        # Color dots by status
        colors = ['green' if p == 1 else 'red' for p in daily['Present']]
        fig.add_trace(go.Scatter(x=daily['Date'], y=[1]*len(daily),
                                 mode='markers', marker=dict(color=colors, size=8),
                                 name='Daily Status', showlegend=False))
        fig.add_trace(go.Scatter(x=daily['Date'], y=daily['Rolling'],
                                 mode='lines', name='10-Day Rolling %',
                                 line=dict(color='navy', width=2), yaxis='y2'))
        fig.update_layout(
            title=f"Attendance Timeline - {info['name']}",
            yaxis=dict(visible=False),
            yaxis2=dict(title='Rolling Attendance %', overlaying='y', side='right', range=[0, 105]),
            height=300, template='plotly_white'
        )
        st.plotly_chart(fig, use_container_width=True)

        # Monthly breakdown
        months_order = ['October', 'November', 'December', 'January', 'February', 'March']
        monthly = student_data.groupby('month_name').agg(
            total=('is_present', 'count'),
            present=('is_present', 'sum'),
            late=('status', lambda x: (x == 'Late').sum()),
        ).reset_index()
        monthly['absent'] = monthly['total'] - monthly['present']
        monthly['pct'] = round(monthly['present'] / monthly['total'] * 100, 1)
        monthly['month_name'] = pd.Categorical(monthly['month_name'], categories=months_order, ordered=True)
        monthly = monthly.sort_values('month_name')

        st.subheader("Monthly Breakdown")
        st.dataframe(
            monthly[['month_name', 'total', 'present', 'absent', 'late', 'pct']].rename(
                columns={'month_name': 'Month', 'total': 'Total Days', 'present': 'Present',
                         'absent': 'Absent', 'late': 'Late', 'pct': 'Attendance %'}
            ),
            use_container_width=True, hide_index=True
        )


def tab_at_risk(df, at_risk_df):
    """At-risk students tab."""
    st.header("At-Risk Students")

    if at_risk_df is None or len(at_risk_df) == 0:
        st.warning("No at-risk student data found. Run `python python/predictive_model.py` first.")
        return

    st.info(f"Found **{len(at_risk_df)}** students flagged as at-risk (below 75% or declining trend)")

    # Color-coded table
    styled = at_risk_df[['student_id', 'name', 'dept_name', 'overall_pct',
                          'recent_2w_pct', 'trend_slope', 'max_consecutive_absent', 'risk_reasons']].copy()
    styled.columns = ['ID', 'Name', 'Dept', 'Overall %', 'Recent 2W %',
                       'Trend', 'Max Consec. Absent', 'Risk Reasons']

    st.dataframe(
        styled.style.background_gradient(subset=['Overall %'], cmap='RdYlGn', vmin=30, vmax=90),
        use_container_width=True, hide_index=True
    )

    # Trend charts for at-risk students
    st.subheader("Individual Trends")
    selected_risk = st.selectbox(
        "Select at-risk student to view trend",
        at_risk_df['student_id'].tolist(),
        format_func=lambda x: f"{x} - {at_risk_df[at_risk_df['student_id']==x]['name'].values[0]} "
                              f"({at_risk_df[at_risk_df['student_id']==x]['overall_pct'].values[0]:.1f}%)"
    )

    if selected_risk:
        student_data = df[df['student_id'] == selected_risk].sort_values('attendance_date')
        rolling = student_data.set_index('attendance_date')['is_present'].rolling(10, min_periods=3).mean() * 100

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=rolling.index, y=rolling.values,
                                 mode='lines', name='10-Day Rolling %',
                                 line=dict(color='steelblue', width=2)))
        fig.add_hline(y=75, line_dash="dash", line_color="red",
                      annotation_text="75% Threshold")
        name = at_risk_df[at_risk_df['student_id'] == selected_risk]['name'].values[0]
        fig.update_layout(title=f"Attendance Trend - {name}",
                          yaxis_title='Attendance %', height=350,
                          template='plotly_white', yaxis_range=[0, 105])
        st.plotly_chart(fig, use_container_width=True)


def tab_anomalies(df, anomalies_df):
    """Anomalies tab."""
    st.header("Detected Anomalies")

    if anomalies_df is None or len(anomalies_df) == 0:
        st.warning("No anomaly data found. Run `python python/anomaly_detection.py` first.")
        return

    # Summary
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Anomalies", len(anomalies_df))
    with col2:
        st.metric("Students Affected", anomalies_df['student_id'].nunique())

    # By type
    type_counts = anomalies_df['anomaly_type'].value_counts().reset_index()
    type_counts.columns = ['Type', 'Count']
    fig = px.pie(type_counts, names='Type', values='Count',
                 title='Anomalies by Type', hole=0.4)
    fig.update_layout(height=350, template='plotly_white')
    st.plotly_chart(fig, use_container_width=True)

    # Filter by type
    anomaly_types = ['All'] + anomalies_df['anomaly_type'].unique().tolist()
    selected_type = st.selectbox("Filter by anomaly type", anomaly_types)

    display = anomalies_df.copy()
    if selected_type != 'All':
        display = display[display['anomaly_type'] == selected_type]

    st.dataframe(
        display[['student_id', 'name', 'anomaly_type', 'period_start', 'period_end',
                 'drop_magnitude', 'details']].rename(
            columns={'student_id': 'ID', 'name': 'Name', 'anomaly_type': 'Type',
                     'period_start': 'Start', 'period_end': 'End',
                     'drop_magnitude': 'Magnitude %', 'details': 'Details'}
        ),
        use_container_width=True, hide_index=True, height=400
    )


def main():
    # Title
    st.title("Student Attendance Management Dashboard")
    st.caption("Oct 2025 - Mar 2026 | 50 Students | 4 Departments")

    # Load data
    df, students, departments, at_risk, anomalies = load_data()

    # Apply filters
    filtered_df = apply_filters(df)

    if len(filtered_df) == 0:
        st.warning("No data matches the current filters.")
        return

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview", "Department Analysis", "Student Detail",
        "At-Risk Students", "Anomalies"
    ])

    with tab1:
        tab_overview(filtered_df)
    with tab2:
        tab_department(filtered_df)
    with tab3:
        tab_student_detail(filtered_df)
    with tab4:
        tab_at_risk(filtered_df, at_risk)
    with tab5:
        tab_anomalies(filtered_df, anomalies)

    # Footer
    st.divider()
    st.caption("Attendance Management System | Data Analytics Portfolio Project")


if __name__ == '__main__':
    main()
