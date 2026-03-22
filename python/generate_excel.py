"""
Attendance Management System - Excel Workbook Generator
Generates attendance_dashboard.xlsx with formulas, conditional formatting, and charts.
"""

import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.utils import get_column_letter

# Style constants
HEADER_FILL = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
HEADER_FONT = Font(bold=True, color='FFFFFF', size=11)
TITLE_FONT = Font(bold=True, size=14, color='2F5496')
SUBTITLE_FONT = Font(bold=True, size=12, color='4472C4')
THIN_BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin'),
)

GREEN_FILL = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
RED_FILL = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
YELLOW_FILL = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
DARK_RED_FILL = PatternFill(start_color='FF6B6B', end_color='FF6B6B', fill_type='solid')
DARK_GREEN_FILL = PatternFill(start_color='2ECC71', end_color='2ECC71', fill_type='solid')


def style_header_row(ws, max_col, row=1):
    """Apply styling to header row."""
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = THIN_BORDER


def auto_width(ws, min_width=10, max_width=30):
    """Auto-adjust column widths."""
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        adjusted = min(max(max_len + 2, min_width), max_width)
        ws.column_dimensions[col_letter].width = adjusted


def create_raw_data_sheet(wb, attendance_df, students_df, departments_df):
    """Sheet 1: Raw attendance data with all records."""
    ws = wb.active
    ws.title = "Raw Data"

    # Merge data for display
    merged = attendance_df.merge(
        students_df[['student_id', 'first_name', 'last_name', 'dept_id', 'section']],
        on='student_id'
    ).merge(
        departments_df[['dept_id', 'dept_name']],
        on='dept_id'
    )

    headers = ['Student ID', 'Name', 'Department', 'Section', 'Date', 'Status',
               'Check-in Time', 'Source', 'Day', 'Month']
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    for idx, row in merged.iterrows():
        r = idx + 2
        ws.cell(row=r, column=1, value=row['student_id'])
        ws.cell(row=r, column=2, value=f"{row['first_name']} {row['last_name']}")
        ws.cell(row=r, column=3, value=row['dept_name'])
        ws.cell(row=r, column=4, value=row['section'])
        ws.cell(row=r, column=5, value=row['attendance_date'])
        ws.cell(row=r, column=6, value=row['status'])
        ws.cell(row=r, column=7, value=str(row['check_in_time']) if pd.notna(row['check_in_time']) else '')
        ws.cell(row=r, column=8, value=row['attendance_source'])
        ws.cell(row=r, column=9, value=row['day_of_week'])
        ws.cell(row=r, column=10, value=row['month'])

    style_header_row(ws, len(headers))
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(merged) + 1}"
    ws.freeze_panes = 'A2'
    auto_width(ws)

    # Conditional formatting on Status column (F)
    last_row = len(merged) + 1
    ws.conditional_formatting.add(
        f'F2:F{last_row}',
        CellIsRule(operator='equal', formula=['"Present"'], fill=GREEN_FILL)
    )
    ws.conditional_formatting.add(
        f'F2:F{last_row}',
        CellIsRule(operator='equal', formula=['"Absent"'], fill=RED_FILL)
    )
    ws.conditional_formatting.add(
        f'F2:F{last_row}',
        CellIsRule(operator='equal', formula=['"Late"'], fill=YELLOW_FILL)
    )

    return ws


def create_daily_attendance_sheet(wb, attendance_df, students_df, departments_df):
    """Sheet 2: Student x Date matrix with P/A/L markings."""
    ws = wb.create_sheet("Daily Attendance")

    # Get sorted unique dates and students
    dates = sorted(attendance_df['attendance_date'].unique())
    student_info = students_df.merge(departments_df[['dept_id', 'dept_name']], on='dept_id')
    student_info = student_info.sort_values(['dept_name', 'student_id'])

    # Headers
    ws.cell(row=1, column=1, value='Student ID')
    ws.cell(row=1, column=2, value='Name')
    ws.cell(row=1, column=3, value='Dept')

    for col_idx, d in enumerate(dates, 4):
        cell = ws.cell(row=1, column=col_idx)
        cell.value = d
        cell.number_format = 'DD-MMM'
        cell.alignment = Alignment(text_rotation=90, horizontal='center')

    # Data rows
    status_map = {'Present': 'P', 'Absent': 'A', 'Late': 'L'}
    pivot = attendance_df.pivot(index='student_id', columns='attendance_date', values='status')

    for row_idx, (_, student) in enumerate(student_info.iterrows(), 2):
        sid = student['student_id']
        ws.cell(row=row_idx, column=1, value=sid)
        ws.cell(row=row_idx, column=2, value=f"{student['first_name']} {student['last_name']}")
        ws.cell(row=row_idx, column=3, value=student['dept_name'])

        for col_idx, d in enumerate(dates, 4):
            if sid in pivot.index and d in pivot.columns:
                status = pivot.loc[sid, d]
                if pd.notna(status):
                    ws.cell(row=row_idx, column=col_idx, value=status_map.get(status, ''))

    last_row = len(student_info) + 1
    last_col = len(dates) + 3
    last_col_letter = get_column_letter(last_col)

    style_header_row(ws, last_col)
    ws.freeze_panes = 'D2'

    # Column widths
    ws.column_dimensions['A'].width = 12
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 8
    for col in range(4, last_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 4

    # Conditional formatting for P/A/L
    data_range = f'D2:{last_col_letter}{last_row}'
    ws.conditional_formatting.add(data_range, CellIsRule(operator='equal', formula=['"P"'], fill=GREEN_FILL))
    ws.conditional_formatting.add(data_range, CellIsRule(operator='equal', formula=['"A"'], fill=RED_FILL))
    ws.conditional_formatting.add(data_range, CellIsRule(operator='equal', formula=['"L"'], fill=YELLOW_FILL))

    return ws, dates, student_info


def create_monthly_summary_sheet(wb, attendance_df, students_df, departments_df, daily_dates, daily_students):
    """Sheet 3: Monthly summary with Excel COUNTIF formulas."""
    ws = wb.create_sheet("Monthly Summary")

    # Group dates by month
    months_order = ['October', 'November', 'December', 'January', 'February', 'March']
    month_date_ranges = {}
    for i, d in enumerate(daily_dates):
        month_name = d.strftime('%B')
        if month_name not in month_date_ranges:
            month_date_ranges[month_name] = {'start_col': i + 4, 'end_col': i + 4}
        else:
            month_date_ranges[month_name]['end_col'] = i + 4

    # Headers
    headers = ['Student ID', 'Name', 'Department']
    for month in months_order:
        headers.extend([f'{month[:3]} Present', f'{month[:3]} Absent', f'{month[:3]} Late', f'{month[:3]} %'])
    headers.extend(['Total Present', 'Total Absent', 'Total Late', 'Overall %'])

    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    # Data rows with COUNTIF formulas
    for row_idx, (_, student) in enumerate(daily_students.iterrows(), 2):
        ws.cell(row=row_idx, column=1, value=student['student_id'])
        ws.cell(row=row_idx, column=2, value=f"{student['first_name']} {student['last_name']}")
        ws.cell(row=row_idx, column=3, value=student['dept_name'])

        col_offset = 4
        for month in months_order:
            if month in month_date_ranges:
                start_col_letter = get_column_letter(month_date_ranges[month]['start_col'])
                end_col_letter = get_column_letter(month_date_ranges[month]['end_col'])
                daily_range = f"'Daily Attendance'!{start_col_letter}{row_idx}:{end_col_letter}{row_idx}"

                # Present count
                ws.cell(row=row_idx, column=col_offset,
                        value=f'=COUNTIF({daily_range},"P")')
                # Absent count
                ws.cell(row=row_idx, column=col_offset + 1,
                        value=f'=COUNTIF({daily_range},"A")')
                # Late count
                ws.cell(row=row_idx, column=col_offset + 2,
                        value=f'=COUNTIF({daily_range},"L")')
                # Percentage
                present_cell = get_column_letter(col_offset)
                late_cell = get_column_letter(col_offset + 2)
                absent_cell = get_column_letter(col_offset + 1)
                ws.cell(row=row_idx, column=col_offset + 3,
                        value=f'=IF(({present_cell}{row_idx}+{absent_cell}{row_idx}+{late_cell}{row_idx})=0,"",'
                              f'ROUND(({present_cell}{row_idx}+{late_cell}{row_idx})/({present_cell}{row_idx}+{absent_cell}{row_idx}+{late_cell}{row_idx})*100,1))')
                ws.cell(row=row_idx, column=col_offset + 3).number_format = '0.0'
            col_offset += 4

        # Totals (sum of monthly values)
        total_col = col_offset
        # Total Present = sum of all monthly present columns
        present_cols = [get_column_letter(4 + i * 4) for i in range(6)]
        ws.cell(row=row_idx, column=total_col,
                value=f'={"+".join([f"{c}{row_idx}" for c in present_cols])}')
        # Total Absent
        absent_cols = [get_column_letter(5 + i * 4) for i in range(6)]
        ws.cell(row=row_idx, column=total_col + 1,
                value=f'={"+".join([f"{c}{row_idx}" for c in absent_cols])}')
        # Total Late
        late_cols = [get_column_letter(6 + i * 4) for i in range(6)]
        ws.cell(row=row_idx, column=total_col + 2,
                value=f'={"+".join([f"{c}{row_idx}" for c in late_cols])}')
        # Overall %
        tp = get_column_letter(total_col)
        ta = get_column_letter(total_col + 1)
        tl = get_column_letter(total_col + 2)
        op = get_column_letter(total_col + 3)
        ws.cell(row=row_idx, column=total_col + 3,
                value=f'=IF(({tp}{row_idx}+{ta}{row_idx}+{tl}{row_idx})=0,"",'
                      f'ROUND(({tp}{row_idx}+{tl}{row_idx})/({tp}{row_idx}+{ta}{row_idx}+{tl}{row_idx})*100,1))')
        ws.cell(row=row_idx, column=total_col + 3).number_format = '0.0'

    last_row = len(daily_students) + 1
    total_cols = len(headers)

    style_header_row(ws, total_cols)
    ws.freeze_panes = 'D2'
    auto_width(ws, min_width=8, max_width=15)

    # Conditional formatting on percentage columns (every 4th column starting from 7)
    pct_columns = [get_column_letter(7 + i * 4) for i in range(6)]
    pct_columns.append(get_column_letter(total_cols))  # Overall %

    for col_letter in pct_columns:
        pct_range = f'{col_letter}2:{col_letter}{last_row}'
        ws.conditional_formatting.add(pct_range, CellIsRule(operator='lessThan', formula=['75'], fill=RED_FILL))
        ws.conditional_formatting.add(pct_range, CellIsRule(
            operator='between', formula=['75', '85'], fill=YELLOW_FILL))
        ws.conditional_formatting.add(pct_range, CellIsRule(operator='greaterThan', formula=['85'], fill=GREEN_FILL))

    return ws


def create_department_summary_sheet(wb, attendance_df, students_df, departments_df):
    """Sheet 4: Department-wise aggregated summary."""
    ws = wb.create_sheet("Department Summary")

    merged = attendance_df.merge(
        students_df[['student_id', 'dept_id']],
        on='student_id'
    ).merge(
        departments_df[['dept_id', 'dept_name', 'dept_full_name']],
        on='dept_id'
    )

    headers = ['Department', 'Full Name', 'Total Students', 'Total Records',
               'Present', 'Absent', 'Late', 'Attendance %']
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    dept_summary = merged.groupby(['dept_name', 'dept_full_name']).agg(
        total_students=('student_id', 'nunique'),
        total_records=('status', 'count'),
        present=('status', lambda x: (x.isin(['Present', 'Late'])).sum()),
        absent=('status', lambda x: (x == 'Absent').sum()),
        late=('status', lambda x: (x == 'Late').sum()),
    ).reset_index()

    dept_summary['present_only'] = dept_summary['present'] - dept_summary['late']
    dept_summary['attendance_pct'] = round(dept_summary['present'] / dept_summary['total_records'] * 100, 2)

    for idx, row in dept_summary.iterrows():
        r = idx + 2
        ws.cell(row=r, column=1, value=row['dept_name'])
        ws.cell(row=r, column=2, value=row['dept_full_name'])
        ws.cell(row=r, column=3, value=row['total_students'])
        ws.cell(row=r, column=4, value=row['total_records'])
        ws.cell(row=r, column=5, value=row['present_only'])
        ws.cell(row=r, column=6, value=row['absent'])
        ws.cell(row=r, column=7, value=row['late'])
        ws.cell(row=r, column=8, value=row['attendance_pct'])

    style_header_row(ws, len(headers))
    auto_width(ws)

    # Conditional formatting on attendance %
    last_row = len(dept_summary) + 1
    ws.conditional_formatting.add(f'H2:H{last_row}', CellIsRule(operator='lessThan', formula=['75'], fill=RED_FILL))
    ws.conditional_formatting.add(f'H2:H{last_row}', CellIsRule(operator='greaterThan', formula=['85'], fill=GREEN_FILL))

    return ws, dept_summary


def create_dashboard_sheet(wb, attendance_df, students_df, departments_df, dept_summary):
    """Sheet 5: Dashboard with charts."""
    ws = wb.create_sheet("Dashboard")

    # Title
    ws.merge_cells('A1:L1')
    title_cell = ws.cell(row=1, column=1, value='Attendance Dashboard - Oct 2025 to Mar 2026')
    title_cell.font = TITLE_FONT
    title_cell.alignment = Alignment(horizontal='center')

    # --- Chart 1: Department-wise Attendance Bar Chart ---
    # Write data for chart
    ws.cell(row=3, column=1, value='Department')
    ws.cell(row=3, column=2, value='Attendance %')
    for i, (_, row) in enumerate(dept_summary.iterrows(), 4):
        ws.cell(row=i, column=1, value=row['dept_name'])
        ws.cell(row=i, column=2, value=row['attendance_pct'])

    chart1 = BarChart()
    chart1.type = 'col'
    chart1.title = 'Department-wise Attendance %'
    chart1.y_axis.title = 'Attendance %'
    chart1.x_axis.title = 'Department'
    chart1.style = 10
    data_ref = Reference(ws, min_col=2, min_row=3, max_row=3 + len(dept_summary))
    cats_ref = Reference(ws, min_col=1, min_row=4, max_row=3 + len(dept_summary))
    chart1.add_data(data_ref, titles_from_data=True)
    chart1.set_categories(cats_ref)
    chart1.shape = 4
    chart1.width = 18
    chart1.height = 12
    ws.add_chart(chart1, 'D3')

    # --- Chart 2: Monthly Attendance Trend Line Chart ---
    merged = attendance_df.merge(
        students_df[['student_id', 'dept_id']], on='student_id'
    ).merge(
        departments_df[['dept_id', 'dept_name']], on='dept_id'
    )

    months_order = ['October', 'November', 'December', 'January', 'February', 'March']
    monthly = merged.groupby('month').agg(
        total=('status', 'count'),
        present=('status', lambda x: x.isin(['Present', 'Late']).sum()),
    ).reset_index()
    monthly['pct'] = round(monthly['present'] / monthly['total'] * 100, 2)

    # Sort by month order
    month_order_map = {m: i for i, m in enumerate(months_order)}
    monthly['sort_key'] = monthly['month'].map(month_order_map)
    monthly = monthly.sort_values('sort_key').reset_index(drop=True)

    start_row = 10 + len(dept_summary)
    ws.cell(row=start_row, column=1, value='Month')
    ws.cell(row=start_row, column=2, value='Attendance %')
    for i, (_, row) in enumerate(monthly.iterrows(), start_row + 1):
        ws.cell(row=i, column=1, value=row['month'][:3])
        ws.cell(row=i, column=2, value=row['pct'])

    chart2 = LineChart()
    chart2.title = 'Monthly Attendance Trend'
    chart2.y_axis.title = 'Attendance %'
    chart2.style = 10
    data_ref2 = Reference(ws, min_col=2, min_row=start_row, max_row=start_row + len(monthly))
    cats_ref2 = Reference(ws, min_col=1, min_row=start_row + 1, max_row=start_row + len(monthly))
    chart2.add_data(data_ref2, titles_from_data=True)
    chart2.set_categories(cats_ref2)
    chart2.width = 18
    chart2.height = 12
    ws.add_chart(chart2, 'D' + str(start_row))

    # --- Chart 3: Overall Status Distribution Pie Chart ---
    status_counts = attendance_df['status'].value_counts()
    pie_start = start_row + len(monthly) + 5
    ws.cell(row=pie_start, column=1, value='Status')
    ws.cell(row=pie_start, column=2, value='Count')
    for i, (status, count) in enumerate(status_counts.items(), pie_start + 1):
        ws.cell(row=i, column=1, value=status)
        ws.cell(row=i, column=2, value=count)

    chart3 = PieChart()
    chart3.title = 'Attendance Status Distribution'
    chart3.style = 10
    data_ref3 = Reference(ws, min_col=2, min_row=pie_start, max_row=pie_start + len(status_counts))
    cats_ref3 = Reference(ws, min_col=1, min_row=pie_start + 1, max_row=pie_start + len(status_counts))
    chart3.add_data(data_ref3, titles_from_data=True)
    chart3.set_categories(cats_ref3)
    chart3.width = 14
    chart3.height = 12
    ws.add_chart(chart3, 'D' + str(pie_start))

    return ws


def create_pivot_data_sheet(wb, attendance_df, students_df, departments_df):
    """Sheet 6: Flat table optimized for pivot table creation."""
    ws = wb.create_sheet("Pivot Data")

    ws.cell(row=1, column=1, value="Instructions: Select this data (A3 onwards), go to Insert > Pivot Table to create interactive summaries.")
    ws.cell(row=1, column=1).font = Font(italic=True, color='666666')
    ws.merge_cells('A1:H1')

    merged = attendance_df.merge(
        students_df[['student_id', 'first_name', 'last_name', 'dept_id', 'section']],
        on='student_id'
    ).merge(
        departments_df[['dept_id', 'dept_name']],
        on='dept_id'
    )

    headers = ['Student ID', 'Name', 'Department', 'Section', 'Date', 'Month', 'Day', 'Status']
    for col, header in enumerate(headers, 1):
        ws.cell(row=3, column=col, value=header)

    for idx, row in merged.iterrows():
        r = idx + 4
        ws.cell(row=r, column=1, value=row['student_id'])
        ws.cell(row=r, column=2, value=f"{row['first_name']} {row['last_name']}")
        ws.cell(row=r, column=3, value=row['dept_name'])
        ws.cell(row=r, column=4, value=row['section'])
        ws.cell(row=r, column=5, value=row['attendance_date'])
        ws.cell(row=r, column=6, value=row['month'])
        ws.cell(row=r, column=7, value=row['day_of_week'])
        ws.cell(row=r, column=8, value=row['status'])

    style_header_row(ws, len(headers), row=3)
    ws.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{len(merged) + 3}"
    auto_width(ws)

    return ws


def main():
    print("Generating Excel workbook...")

    # Load data
    data_dir = 'data/raw'
    attendance_df = pd.read_csv(f'{data_dir}/attendance.csv')
    students_df = pd.read_csv(f'{data_dir}/students.csv')
    departments_df = pd.read_csv(f'{data_dir}/departments.csv')

    # Convert date column
    attendance_df['attendance_date'] = pd.to_datetime(attendance_df['attendance_date']).dt.date

    wb = Workbook()

    # Sheet 1: Raw Data
    print("  Creating Raw Data sheet...")
    create_raw_data_sheet(wb, attendance_df, students_df, departments_df)

    # Sheet 2: Daily Attendance
    print("  Creating Daily Attendance sheet...")
    _, daily_dates, daily_students = create_daily_attendance_sheet(
        wb, attendance_df, students_df, departments_df
    )

    # Sheet 3: Monthly Summary (with COUNTIF formulas)
    print("  Creating Monthly Summary sheet...")
    create_monthly_summary_sheet(wb, attendance_df, students_df, departments_df, daily_dates, daily_students)

    # Sheet 4: Department Summary
    print("  Creating Department Summary sheet...")
    _, dept_summary = create_department_summary_sheet(wb, attendance_df, students_df, departments_df)

    # Sheet 5: Dashboard with Charts
    print("  Creating Dashboard sheet...")
    create_dashboard_sheet(wb, attendance_df, students_df, departments_df, dept_summary)

    # Sheet 6: Pivot Data
    print("  Creating Pivot Data sheet...")
    create_pivot_data_sheet(wb, attendance_df, students_df, departments_df)

    # Save
    output_path = 'excel/attendance_dashboard.xlsx'
    wb.save(output_path)
    print(f"\nExcel workbook saved to: {output_path}")
    print("Sheets created: Raw Data, Daily Attendance, Monthly Summary, Department Summary, Dashboard, Pivot Data")


if __name__ == '__main__':
    main()
