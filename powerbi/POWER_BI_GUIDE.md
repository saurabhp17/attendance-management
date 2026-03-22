# Power BI Dashboard Guide

Step-by-step guide to create an interactive attendance dashboard in Power BI Desktop.

---

## Prerequisites

1. Download and install [Power BI Desktop](https://powerbi.microsoft.com/desktop/)
2. Ensure the following files exist in `data/processed/`:
   - `cleaned_attendance.csv`
   - `student_summary.csv`
   - `department_summary.csv`

---

## Step 1: Import Data

1. Open Power BI Desktop
2. Click **Get Data** > **Text/CSV**
3. Import these files one at a time:
   - `data/processed/cleaned_attendance.csv`
   - `data/processed/student_summary.csv`
   - `data/processed/department_summary.csv`
4. Click **Transform Data** to open Power Query Editor
5. Verify column types:
   - `attendance_date` should be **Date** type
   - `is_present` should be **Whole Number**
   - `attendance_pct` should be **Decimal Number**
6. Click **Close & Apply**

---

## Step 2: Create Relationships

1. Go to **Model View** (left sidebar)
2. Create relationships:
   - `cleaned_attendance[student_id]` -> `student_summary[student_id]` (Many-to-One)
   - `cleaned_attendance[dept_name]` -> `department_summary[dept_name]` (Many-to-One)

---

## Step 3: Create DAX Measures

Click **New Measure** in the Modeling tab and add these measures:

### Attendance Rate
```dax
Attendance Rate =
DIVIDE(
    CALCULATE(COUNTROWS(cleaned_attendance), cleaned_attendance[is_present] = 1),
    COUNTROWS(cleaned_attendance)
) * 100
```

### Total Present
```dax
Total Present =
CALCULATE(COUNTROWS(cleaned_attendance), cleaned_attendance[status] IN {"Present", "Late"})
```

### Total Absent
```dax
Total Absent =
CALCULATE(COUNTROWS(cleaned_attendance), cleaned_attendance[status] = "Absent")
```

### Students Below 75%
```dax
Students Below 75 =
COUNTROWS(
    FILTER(
        SUMMARIZE(
            cleaned_attendance,
            cleaned_attendance[student_id],
            "Rate", [Attendance Rate]
        ),
        [Rate] < 75
    )
)
```

### Monthly Attendance
```dax
Monthly Attendance =
CALCULATE(
    [Attendance Rate],
    DATESMTD(cleaned_attendance[attendance_date])
)
```

---

## Step 4: Build Dashboard Pages

### Page 1: Overview

| Visual | Type | Fields |
|--------|------|--------|
| Total Students | Card | `DISTINCTCOUNT(student_id)` |
| Attendance Rate | Card | `[Attendance Rate]` measure |
| Students Below 75% | Card | `[Students Below 75]` measure |
| Working Days | Card | `DISTINCTCOUNT(attendance_date)` |
| Daily Trend | Line Chart | X: `attendance_date`, Y: `[Attendance Rate]` |
| Status Split | Donut Chart | Legend: `status`, Values: `COUNT(attendance_id)` |
| Monthly Trend | Clustered Bar | X: `month_name`, Y: `[Attendance Rate]` |

**Layout**: Cards across the top row, line chart spanning full width in middle, donut and bar side-by-side at bottom.

### Page 2: Department Analysis

| Visual | Type | Fields |
|--------|------|--------|
| Dept Comparison | Clustered Bar | X: `dept_name`, Y: `[Attendance Rate]` |
| Dept x Month | Matrix | Rows: `dept_name`, Columns: `month_name`, Values: `[Attendance Rate]` |
| Section Compare | Grouped Bar | X: `dept_name`, Y: `[Attendance Rate]`, Legend: `section` |

**Conditional Formatting**: On the Matrix visual, apply background color scale (Red < 75, Yellow 75-85, Green > 85).

### Page 3: Student Detail

| Visual | Type | Fields |
|--------|------|--------|
| Student Table | Table | `student_id`, `name`, `dept_name`, `section`, `attendance_pct` |
| Individual Trend | Line Chart | X: `attendance_date`, Y: `[Attendance Rate]` |
| Status Breakdown | Stacked Bar | X: `month_name`, Y: count, Legend: `status` |

**Conditional Formatting**: On the table, apply data bars to `attendance_pct` column. Color-code rows where `attendance_pct < 75` in red.

---

## Step 5: Add Slicers

Add these slicer visuals to each page:

1. **Date Slicer**: Field = `attendance_date`, Type = Between (date range)
2. **Department Slicer**: Field = `dept_name`, Type = Dropdown
3. **Student Slicer**: Field = `name`, Type = Dropdown (Page 3 only)
4. **Month Slicer**: Field = `month_name`, Type = Tiles

Enable **Sync Slicers** (View > Sync Slicers) to keep date and department slicers synchronized across pages.

---

## Step 6: Formatting

1. **Theme**: Go to View > Themes > Select a professional theme (e.g., "Executive" or "Innovate")
2. **Title**: Add text boxes with page titles
3. **Tooltips**: Enable tooltips on charts showing `student_id`, `name`, and `attendance_pct`
4. **Number Format**: Set attendance percentages to 1 decimal place with "%" suffix
5. **Colors**: Use consistent colors:
   - Present: Green (#2ECC71)
   - Absent: Red (#E74C3C)
   - Late: Yellow (#F39C12)

---

## Step 7: Save & Publish

1. Save as `attendance_dashboard.pbix` in the `powerbi/` folder
2. Optional: Publish to Power BI Service for online sharing
   - Sign in with a Power BI account
   - Click **Publish** > Select workspace
   - Share the dashboard link
