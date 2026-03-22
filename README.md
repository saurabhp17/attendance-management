# Attendance Management System

A complete end-to-end **Data Analytics** project that tracks, analyzes, and visualizes student attendance data with insights and interactive dashboards.

Built with **SQL**, **Excel**, **Python**, **Streamlit**, and **Power BI** to demonstrate full-stack analytics capabilities.

---

## Key Features

- **Realistic Dataset**: 50 students, 4 departments, 6 months of attendance data with realistic patterns
- **SQL Analytics**: Relational schema with 10 analytical queries and 4 dashboard-ready views
- **Excel Dashboard**: Automated workbook with COUNTIF formulas, conditional formatting, and charts
- **Python Analysis**: Jupyter notebook with 7+ visualizations and trend analysis
- **Predictive Model**: Identifies students at risk of falling below 75% attendance
- **Anomaly Detection**: Detects sudden drops, unusual timestamps, and day-specific patterns
- **Streamlit Dashboard**: 5-tab interactive web dashboard with filters and live charts
- **Power BI Guide**: Step-by-step instructions with DAX measures

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Database | MySQL 8.0 |
| Data Generation | Python (Faker, pandas, numpy) |
| Analysis | pandas, matplotlib, seaborn |
| ML / Prediction | scikit-learn (Decision Tree, Logistic Regression) |
| Anomaly Detection | scipy (z-scores, IQR) |
| Excel | openpyxl (programmatic generation) |
| Interactive Dashboard | Streamlit + Plotly |
| BI Tool | Power BI Desktop |

---

## Project Structure

```
attendance-management/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                        # Generated CSVs
│   │   ├── students.csv
│   │   ├── departments.csv
│   │   ├── attendance.csv
│   │   └── student_profiles.csv
│   └── processed/                  # Cleaned data & outputs
│       ├── cleaned_attendance.csv
│       ├── student_summary.csv
│       ├── department_summary.csv
│       ├── at_risk_students.csv
│       ├── anomalies.csv
│       └── anomaly_plots/
├── sql/
│   ├── 01_schema.sql              # Database schema
│   ├── 02_insert_data.sql         # Data loading
│   ├── 03_queries.sql             # 10 analytical queries
│   └── 04_views.sql               # 4 dashboard views
├── excel/
│   └── attendance_dashboard.xlsx  # Excel with formulas & charts
├── python/
│   ├── generate_data.py           # Data generation script
│   ├── generate_excel.py          # Excel workbook generator
│   ├── analysis.ipynb             # Analysis notebook
│   ├── predictive_model.py        # At-risk student prediction
│   └── anomaly_detection.py       # Anomaly detection
├── streamlit/
│   ├── app.py                     # Interactive dashboard
│   └── .streamlit/config.toml     # Theme config
├── powerbi/
│   └── POWER_BI_GUIDE.md          # Step-by-step Power BI guide
└── docs/
    └── er_diagram.md              # Database ER diagram (Mermaid)
```

---

## Setup & Usage (Step-by-Step for Windows)

> These instructions assume a **fresh Windows laptop** with nothing installed.
> For Mac/Linux users, replace `python` with `python3` and `pip` with `pip3` in all commands.

---

### Step 0: Install Prerequisites

#### A. Install Python

1. Go to https://www.python.org/downloads/
2. Click **"Download Python 3.x.x"** (latest version)
3. Run the installer
4. **IMPORTANT**: Check the box **"Add Python to PATH"** at the bottom of the installer
5. Click **"Install Now"**
6. After installation, verify by opening **Command Prompt** (search "cmd" in Start menu) and typing:
   ```
   python --version
   ```
   You should see something like `Python 3.13.x`

#### B. Install Git (Optional - only if cloning from GitHub)

1. Go to https://git-scm.com/download/win
2. Download and install with default settings
3. Verify: open Command Prompt and type:
   ```
   git --version
   ```

#### C. Install MySQL (Optional - only for SQL part)

1. Go to https://dev.mysql.com/downloads/installer/
2. Download **MySQL Installer (Community)**
3. Choose **"Developer Default"** setup type
4. Follow the wizard, set a root password (remember it!)
5. Verify: open Command Prompt and type:
   ```
   mysql --version
   ```

> **Note**: MySQL is optional. The project works fully without it using CSV files.

#### D. Install Power BI Desktop (Optional - only for Power BI part)

1. Go to https://powerbi.microsoft.com/desktop/
2. Click **"Download free"**
3. Install from Microsoft Store or direct download

---

### Step 1: Download the Project

**Option A - Using Git:**
```
git clone <repo-url>
cd attendance-management
```

**Option B - Without Git:**
1. Download the project as a ZIP file from GitHub
2. Extract the ZIP to a folder (e.g., `C:\Users\YourName\Desktop\attendance-management`)
3. Open Command Prompt and navigate to the folder:
   ```
   cd C:\Users\YourName\Desktop\attendance-management
   ```

---

### Step 2: Install Python Packages

Run this command in Command Prompt (inside the project folder):

```
pip install -r requirements.txt
```

If you get an error about `pip`, try:
```
python -m pip install -r requirements.txt
```

Wait for all packages to install (may take 2-3 minutes).

---

### Step 3: Generate the Dataset

```
python python/generate_data.py --skip-mysql
```

**What this does:**
- Creates 50 students across 4 departments
- Generates ~6,250 attendance records for 6 months (Oct 2025 - Mar 2026)
- Saves CSV files to `data/raw/`

**Expected output:**
```
Generating attendance data...
Exported CSVs to data/raw/
  - students.csv: 50 rows
  - departments.csv: 4 rows
  - attendance.csv: ~6250 rows
```

---

### Step 4: Generate the Excel Workbook

```
python python/generate_excel.py
```

**What this does:**
- Creates `excel/attendance_dashboard.xlsx` with 6 sheets
- Includes COUNTIF formulas, conditional formatting, and charts

**To view:** Open `excel/attendance_dashboard.xlsx` in Microsoft Excel or Google Sheets.

---

### Step 5: Run the Analysis Notebook

```
jupyter notebook python/analysis.ipynb
```

**What this does:**
- Opens Jupyter Notebook in your web browser
- If the browser doesn't open automatically, copy the URL shown in Command Prompt (looks like `http://localhost:8888/...`)

**Inside the notebook:**
1. Click the first cell and press **Shift + Enter** to run it (installs packages)
2. Go to **Kernel > Restart** to restart the kernel
3. Then click **Cell > Run All** to run all cells
4. Wait for all visualizations to generate
5. Cleaned data is exported to `data/processed/`

> If `jupyter` command is not found, install it: `pip install jupyter`

---

### Step 6: Run the Predictive Model

```
python python/predictive_model.py
```

**What this does:**
- Analyzes attendance patterns to flag at-risk students
- Uses rule-based logic + ML (Decision Tree, Logistic Regression)
- Saves results to `data/processed/at_risk_students.csv`

**Expected output:** List of ~18 students at risk of falling below 75% attendance.

---

### Step 7: Run Anomaly Detection

```
python python/anomaly_detection.py
```

**What this does:**
- Detects sudden attendance drops
- Finds unusual check-in timestamps
- Identifies day-specific absence patterns
- Saves results to `data/processed/anomalies.csv`
- Generates anomaly plots in `data/processed/anomaly_plots/`

---

### Step 8: Launch the Streamlit Dashboard

```
streamlit run streamlit/app.py
```

**What this does:**
- Opens an interactive web dashboard in your browser at `http://localhost:8501`
- Missing packages are auto-installed

**Dashboard has 5 tabs:**
1. **Overview** - KPIs, daily trend, monthly comparison
2. **Department Analysis** - Department comparison, section breakdown, heatmap
3. **Student Detail** - Individual student profile and timeline
4. **At-Risk Students** - Flagged students with risk reasons
5. **Anomalies** - Detected irregular patterns

**To stop:** Press `Ctrl + C` in the Command Prompt.

---

### Step 9: SQL Queries (Optional - requires MySQL)

If you have MySQL installed:

```
mysql -u root -p < sql/01_schema.sql
mysql -u root -p < sql/02_insert_data.sql
```

Then run the analytical queries:
```
mysql -u root -p attendance_management < sql/03_queries.sql
```

Or open `sql/03_queries.sql` in MySQL Workbench and run queries one by one.

> **Without MySQL:** You can still read the SQL files to understand the queries. They are well-commented and can be used in any SQL tool or interview.

---

### Step 10: Power BI Dashboard (Optional)

1. Open Power BI Desktop
2. Follow the step-by-step guide in `powerbi/POWER_BI_GUIDE.md`
3. Import CSV files from `data/processed/`
4. Create visuals and DAX measures as described in the guide

---

## Quick Start (TL;DR)

For those who just want to run everything quickly:

```
pip install -r requirements.txt
python python/generate_data.py --skip-mysql
python python/generate_excel.py
python python/predictive_model.py
python python/anomaly_detection.py
streamlit run streamlit/app.py
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `python` not found | Use `python3` instead, or reinstall Python with "Add to PATH" checked |
| `pip` not found | Use `python -m pip install` instead of `pip install` |
| `ModuleNotFoundError` | Run `pip install <module-name>` for the missing module |
| Jupyter won't open | Run `pip install jupyter` then try again |
| Streamlit won't start | Run `pip install streamlit` then try again |
| Port 8501 already in use | Close other Streamlit instances or use `streamlit run streamlit/app.py --server.port 8502` |
| Excel file won't open | Install Microsoft Excel or upload to Google Sheets |
| MySQL connection error | Ensure MySQL is running and check username/password |

---

## SQL Queries Reference (Optional)

If using MySQL:

```
mysql -u root -p < sql/01_schema.sql
mysql -u root -p < sql/02_insert_data.sql
mysql -u root -p < sql/03_queries.sql
```

---

## Key Insights

1. **Monday Effect**: Attendance dips on Mondays across all departments
2. **Exam Boost**: 10-15% attendance increase during exam periods
3. **At-Risk Students**: ~18 students flagged as at-risk using rule-based and ML approaches
4. **Anomalies**: Sudden attendance drops detected in students who were previously regular
5. **Department Variation**: Attendance rates vary across departments, reflecting different student profiles

---

## Future Enhancements

- Real-time attendance tracking with barcode/QR scanning
- Email/SMS alerts for parents when attendance drops below threshold
- Integration with LMS (Learning Management System)
- Mobile app for attendance marking
- Advanced ML models (LSTM for time-series prediction)

---

## Author

Built as a Data Analytics portfolio project demonstrating end-to-end skills in data generation, SQL, Excel, Python, and BI tools.
