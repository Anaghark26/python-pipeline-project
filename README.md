# CivicPulse – Broadband Customer Service Analytics Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red.svg)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/Database-DuckDB-yellow.svg](https://duckdb.org/)
[![Pandas](https://img.shields.io/badge/Data-Pandas-purple.svg)](https://pandas.pydata.org/)

CivicPulse is a Python-based data pipeline and analytics platform designed to analyze broadband customer service tickets, identify recurring complaints, evaluate resolution performance, and generate actionable business insights.

The platform processes monthly customer complaint records, validates data quality, identifies repeated customer issues, stores structured data in DuckDB, and provides analytical insights through centralized KPI calculations, interactive dashboards, and PDF reports.

## Live Dashboard

Explore the deployed CivicPulse dashboard:

**(https://python-pipeline-project-lfppxgrox4gubmn7dkkn3i.streamlit.app/)**

The dashboard allows users to explore complaint patterns, ticket resolution times, open backlog, and SLA performance using interactive filters and visualizations.

## Project Objectives

- Build a reliable data ingestion and validation pipeline.
- Identify invalid records and recurring customer complaints.
- Maintain rejected records with appropriate rejection reasons.
- Store validated ticket data in DuckDB.
- Build structured warehouse tables for analytical queries.
- Implement centralized KPI calculations.
- Develop an interactive Streamlit dashboard.
- Generate PDF analytical reports and visualizations.
- Support data-driven analysis of customer service performance.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Data processing and analytics |
| Pandas | Data manipulation and analysis |
| DuckDB | Data storage and analytical queries |
| SQL | Data warehouse creation and transformations |
| Streamlit | Interactive dashboard development |
| Matplotlib | Report visualizations |
| Pytest / Unittest | Automated testing |
| Git & GitHub | Version control and collaboration |
| Docker | Application containerization |

## Project Architecture

```text
Monthly Customer Ticket CSV Files
                |
                v
     Data Ingestion & QA
                |
                v
     Initial Quality Checks
                |
                v
      Data Validation
                |
                v
 Repeat Complaint Identification
                |
                v
       Validated DuckDB
                |
                v
       Data Warehouse
                |
                v
       Centralized KPIs
                |
        +-------+-------+
        |               |
        v               v
 Streamlit Dashboard  PDF Report
        |               |
        +-------+-------+
                |
                v
       Business Insights
```

## Project Structure

```text
python-pipeline-project/
│
├── docs/
│   └── design.md
│
├── reports/
│   ├── CivicPulse_Analytics_Report.pdf
│   ├── tickets_by_issue.png
│   └── tickets_by_state.png
│
├── sql/
│   ├── dim_category.sql
│   ├── fact_ticket.sql
│   └── daily_tickets.sql
│
├── tests/
│   ├── test_measures.py
│   └── test_repeat_load.py
│
├── TB_tickets_Nov25_Oct26/
│   ├── Monthly ticket CSV files
│   └── TB_tickets_targets.csv
│
├── Loader_and_checks_task_01.py
├── validation.py
├── rejected_rows.py
├── measures.py
├── build_warehouse.py
├── export_tables.py
├── runs_sql.py
├── dashboard.py
├── app.py
├── report.py
├── pipeline.py
├── requirements.txt
├── Dockerfile
├── README.md
│
├── civicpulse_task_01.duckdb
└── civicpulse_validated.duckdb
```

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- DuckDB
- Terminal or command-line interface
- Docker (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/Anaghark26/python-pipeline-project.git
cd python-pipeline-project
```

### 2. Create a Virtual Environment

```bash
python3.11 -m venv venv
```

### 3. Activate the Environment

**macOS / Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

## Data Pipeline

### Task 01 – Data Loading and Initial Quality Checks

**File:** `Loader_and_checks_task_01.py`

The ingestion module loads monthly customer ticket CSV files and performs initial data quality checks before storing records in DuckDB.

#### Features

- Reads monthly customer ticket CSV files.
- Checks required columns and mandatory fields.
- Identifies invalid records.
- Handles duplicate ticket IDs deterministically.
- Loads valid records into DuckDB.
- Preserves rejected records for quality review.
- Maintains file-level processing counts in `run_log`.

#### Run the Loader

Process the first monthly CSV file:

```bash
./venv/bin/python Loader_and_checks_task_01.py
```

Process all twelve monthly CSV files:

```bash
./venv/bin/python Loader_and_checks_task_01.py --all
```

#### Output Database

```text
civicpulse_task_01.duckdb
```

#### Run Log Verification

```sql
SELECT
    source_file,
    rows_read,
    rows_loaded,
    rows_set_aside
FROM run_log;
```

### Task 02 – Data Validation and Repeat Complaint Detection

**File:** `validation.py`

The validation module performs further checks on ticket records and prepares a reliable dataset for downstream analysis.

#### Features

- Validates ticket records.
- Checks mandatory fields and data consistency.
- Identifies repeated customer complaints.
- Handles repeat complaints across monthly file boundaries.
- Stores rejected records with rejection reasons.
- Maintains processing information in `run_log`.

#### Repeat Customer and Issue Validation

CivicPulse identifies tickets raised by the same customer for the same issue within a seven-day period.

Matching ticket groups are set aside and recorded in `rejected_records`.

The validation logic handles month boundaries and prevents chained matches from extending a group beyond the seven-day limit.

#### Output Database

```text
civicpulse_validated.duckdb
```

This database contains validated ticket records and supporting tables used by the warehouse, dashboard, and analytical report.

## Data Warehouse

The warehouse layer organizes validated data into analytical tables using SQL and DuckDB.

**Build Script:** `build_warehouse.py`

### Warehouse Tables

| Table | Type | Purpose |
|---|---|---|
| `fact_tickets` | Fact Table | Stores ticket-level information for analytical queries |
| `dim_categorys` | Dimension Table | Stores unique complaint categories |
| `daily_ticket` | Summary Table | Stores daily aggregated ticket information |

### Data Grain

- **Fact Table:** One row represents one customer ticket.
- **Category Dimension:** One row represents one unique complaint category.
- **Daily Summary:** One row represents a date and its applicable reporting dimensions.

### Build the Warehouse

```bash
./venv/bin/python build_warehouse.py
```

The script executes the warehouse SQL files in the required order and displays the record counts of the generated tables.

### Verify Warehouse Tables

```sql
SHOW TABLES;
```

Inspect ticket-level data:

```sql
SELECT *
FROM fact_tickets
LIMIT 10;
```

Inspect the category dimension:

```sql
SELECT *
FROM dim_categorys
LIMIT 10;
```

Inspect the daily summary:

```sql
SELECT *
FROM daily_ticket
LIMIT 10;
```

## Centralized KPI Measures

**File:** `measures.py`

CivicPulse implements five centralized analytical measures in a single Python module.

The same calculations are used by the interactive dashboard and analytical report to maintain consistency across reporting components.

| KPI | Description |
|---|---|
| Ticket Volume | Total number of customer tickets |
| Median Time to Close | Median time taken to close tickets, measured in days |
| 90th Percentile Time to Close | 90th percentile of ticket closure time, measured in days |
| Open Backlog | Number of tickets currently in the `OPEN` state |
| SLA Achievement | Percentage of eligible closed tickets resolved within their applicable SLA targets |

### SLA Analysis

SLA achievement is calculated using issue-specific and customer-plan-specific target times.

The calculation considers eligible closed tickets and excludes records without applicable SLA targets.

This enables the platform to evaluate service performance against defined resolution expectations.

## Interactive Dashboard

**Live Application:** [CivicPulse Streamlit Dashboard](https://python-pipeline-project-lfppxgrox4gubmn7dkkn3i.streamlit.app/)

### Files

| File | Purpose |
|---|---|
| `dashboard.py` | Dashboard implementation and visualizations |
| `app.py` | Streamlit application entry point |
| `measures.py` | Centralized KPI calculations |

### Dashboard Features

#### KPI Cards

- Total Tickets
- Median Closure Time
- 90th Percentile Closure Time
- Open Backlog
- SLA Achievement

#### Visualizations

- Ranked Complaint Categories
- Tickets by Issue
- Tickets by State
- Daily Ticket Trends

#### Interactive Filters

Users can filter ticket data using:

- Date Range
- Complaint Category
- Area

The KPI cards, ranked categories, and visualizations update according to the selected filters.

### Run the Dashboard Locally

From the project root directory:

```bash
./venv/bin/streamlit run app.py
```

The application opens in the browser using the local Streamlit server.

### Dashboard Data Source

```text
civicpulse_validated.duckdb
```

The dashboard reads ticket-level data from the warehouse table `fact_tickets` and uses the centralized measures defined in `measures.py`.

## Analytical Report

**File:** `report.py`

CivicPulse generates a PDF analytical report containing KPI summaries and visualizations for service performance analysis.

### Features

- Uses centralized KPI calculations from `measures.py`.
- Generates ticket distribution visualizations.
- Summarizes ticket status and complaint patterns.
- Provides analytical insights for business review.
- Produces a PDF report for offline analysis and documentation.

### Generate the Report

```bash
./venv/bin/python report.py
```

### Report Outputs

Generated files are stored in the `reports/` directory.

```text
reports/
├── CivicPulse_Analytics_Report.pdf
├── tickets_by_issue.png
└── tickets_by_state.png
```

## Testing

CivicPulse includes automated tests to verify the correctness of analytical measures and pipeline behavior.

### Test Coverage

- Ticket Volume
- Median Time to Close
- 90th Percentile Time to Close
- Open Backlog
- SLA Achievement
- Repeat-load behavior
- Duplicate ticket handling

### Run the Test Suite

```bash
./venv/bin/python -m pytest -v
```

### Test Results

| Test Category | Result |
|---|---|
| KPI Measure Tests | 5 Passed |
| Existing Pipeline Tests | 3 Passed |
| **Total** | **8 Passed** |

The KPI tests use manually created sample datasets with known expected results to verify calculation correctness.

## Docker

Docker support is available for containerizing the application.

### Build the Docker Image

```bash
docker build -t civicpulse .
```

### Run the Container

```bash
docker run --rm civicpulse
```

## Team and Role Distribution

| Team Member | Role | Responsibilities | Tools / Focus Area | GitHub |
|---|---|---|---|---|
| Pratham Nema | Data Ingestion & QA Lead | Data loading, raw ingestion, schema validation, null and duplicate checks, data quality assurance | Python, ETL, SQL | Pratham Nema |
| Anagha RK | Data Warehouse & BI Developer | Warehouse schema, fact and dimension tables, data modeling, KPI development | SQL, DuckDB, Data Modeling | Anagha RK |
| Nihar Tambe | BI Visualization Developer | Dashboard design, interactive filters, data visualization, analytical reporting | Python, Streamlit, Pandas | [NiharTambe20](https://github.com/NiharTambe20) |
| Brahmmarouthu Shashank | BI Visualization & Reporting Analyst | Dashboard development, visual integration, insights documentation, final reporting | BI, Visualization, Markdown | BrahmmarouthuShashank12 |

## Project Links

- **Live Dashboard:** [CivicPulse Streamlit App](https://python-pipeline-project-lfppxgrox4gubmn7dkkn3i.streamlit.app/)
- **GitHub Repository:** [Python Pipeline Project](https://github.com/Anaghark26/python-pipeline-project)

## Conclusion

CivicPulse demonstrates an end-to-end data analytics workflow, from raw customer ticket ingestion and data quality validation to structured warehouse storage, centralized KPI calculations, interactive visualization, and analytical reporting.

The platform helps identify recurring complaint patterns, evaluate ticket resolution performance, monitor open backlog, and assess SLA achievement, supporting more informed customer service decisions.
