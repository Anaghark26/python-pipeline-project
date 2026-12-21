CivicPulse – Broadband Customer Service Analytics Platform

Project Overview

CivicPulse is a Python-based data pipeline and analytics platform designed to analyze broadband customer service tickets.

The project processes monthly customer complaint records, validates data quality, identifies repeated customer issues, stores structured data in DuckDB, and generates analytical insights through KPI measures, interactive dashboards, and reports.

The primary goal is to understand recurring customer complaints, ticket resolution times, backlog, and Service Level Agreement (SLA) performance.

Objectives

* Build a reliable data ingestion and validation pipeline.
* Identify invalid records and recurring customer complaints.
* Store validated ticket data in DuckDB.
* Build structured fact, dimension, and daily summary tables.
* Implement centralized analytical KPI measures.
* Develop an interactive Streamlit dashboard.
* Generate analytical reports for business insights.

Technology Stack

Technology	Purpose
Python 3.11+	Data processing and analytics
Pandas	Data manipulation and analysis
DuckDB	Data storage and analytical queries
SQL	Data warehouse table creation and transformations
Streamlit	Interactive dashboard development
Matplotlib	Report visualizations
Pytest / Unittest	Testing and validation
Git & GitHub	Version control and collaboration
Docker	Containerization

Project Structure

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

Requirements

* Python 3.11 or higher
* Git
* DuckDB
* Docker (optional)

Setup Instructions

1. Clone the Repository

git clone https://github.com/Anaghark26/python-pipeline-project.git
cd python-pipeline-project

2. Create a Virtual Environment

python3.11 -m venv venv

3. Activate the Environment

For macOS / Linux:

source venv/bin/activate

For Windows:

venv\Scripts\activate

4. Install Dependencies

pip install -r requirements.txt

⸻

Data Pipeline

Task 01 – Data Loading and Initial Checks

The ingestion module loads monthly customer ticket CSV files into DuckDB.

File

Loader_and_checks_task_01.py

Features

* Reads monthly CSV files.
* Displays column names and sample records.
* Checks mandatory fields.
* Sets aside invalid records.
* Handles duplicate ticket IDs deterministically.
* Loads valid records into DuckDB.
* Records file-level processing counts in run_log.

Run the Loader

Process the first monthly CSV:

./venv/bin/python Loader_and_checks_task_01.py

Process all twelve monthly CSV files:

./venv/bin/python Loader_and_checks_task_01.py --all

The loader creates or updates:

civicpulse_task_01.duckdb

Verify the Run Log

SELECT source_file, rows_read, rows_loaded, rows_set_aside
FROM run_log;

⸻

Task 02 – Data Validation

File

validation.py

Objective

Validate monthly customer ticket records and prepare a reliable dataset for downstream analytics.

Features

* Initializes the required DuckDB tables.
* Validates ticket records.
* Checks mandatory fields and data consistency.
* Identifies recurring customer complaints.
* Stores rejected records with rejection reasons.
* Maintains processing information in run_log.

Repeat Customer and Issue Validation

The pipeline identifies tickets raised by the same customer for the same issue within a seven-day period.

Matching ticket groups are set aside and recorded in rejected_records.

The validation process handles month boundaries and prevents chained matches from extending a group beyond the seven-day limit.

Output Database

civicpulse_validated.duckdb

⸻

Data Warehouse – Week 3

Objective

Build structured warehouse tables using SQL files and execute them through a Python script.

The warehouse supports analytical queries, KPI calculations, and dashboard reporting.

SQL Tables

Dimension Table – dim_category

File: sql/dim_category.sql

Purpose: Stores unique ticket categories used to organize and analyze customer complaints.

Grain: One row represents one unique ticket category.

Fact Table – fact_tickets

Purpose: Stores ticket-level information for customer ticket analysis.

Grain: One row represents one customer ticket.

Daily Summary Table – daily_ticket

Purpose: Stores daily aggregated ticket information for reporting and trend analysis.

Grain: One row represents a reporting date and its applicable grouping dimensions.

SQL Execution

The warehouse SQL files are executed through the Python warehouse-building script.

Run:

./venv/bin/python build_warehouse.py

The script executes the SQL files in the required order and displays the number of records created in each table.

Verification

Check available tables:

SHOW TABLES;

Check the fact table:

SELECT * FROM fact_tickets LIMIT 10;

Check the category dimension:

SELECT * FROM dim_categorys LIMIT 10;

Check the daily summary:

SELECT * FROM daily_ticket LIMIT 10;

⸻

KPI Measures – Week 3

Objective

Implement five centralized KPI measures in one Python module and use the same calculations across the dashboard and analytical report.

Measures Implemented

All five measures are implemented in measures.py.

KPI	Description
Ticket Volume	Total number of customer tickets.
Median Time to Close	Median time taken to close tickets, measured in days.
90th Percentile Time to Close	90th percentile of ticket closure time, measured in days.
Open Backlog	Number of tickets currently in the OPEN state.
SLA Achievement	Percentage of eligible closed tickets resolved within their applicable SLA targets.

Centralized KPI Calculation

The measures.py module ensures that the dashboard and analytical report use the same KPI definitions and calculations.

This avoids inconsistent results across different reporting components.

⸻

Interactive Dashboard

Objective

Develop an interactive dashboard to visualize ticket performance, complaint trends, and SLA-related metrics.

Files

* dashboard.py – Dashboard implementation.
* app.py – Streamlit application entry point.
* measures.py – Centralized KPI calculations.

Dashboard Features

KPI Cards

* Total Tickets
* Median Closure Time
* 90th Percentile Closure Time
* Open Backlog
* SLA Achievement

Visualizations

* Tickets by Issue
* Tickets by State
* Ranked Complaint Categories
* Daily Ticket Trends

Interactive Filters

Users can filter dashboard data using:

* Date Range
* Complaint Category
* Area

The KPI cards and visualizations update according to the selected filters.

Run the Dashboard

From the project root directory:

./venv/bin/streamlit run app.py

The dashboard opens in the browser using the local Streamlit server.

The dashboard reads validated ticket data from:

civicpulse_validated.duckdb

⸻

Analytical Report

Objective

Generate a PDF analytical report containing KPI summaries and visualizations.

File

report.py

Features

* Uses centralized KPI calculations from measures.py.
* Generates ticket distribution visualizations.
* Summarizes ticket status and complaint patterns.
* Produces a PDF report for analytical review.

Generate the Report

./venv/bin/python report.py

Report Outputs

The report and visualizations are stored in the reports/ directory.

* CivicPulse_Analytics_Report.pdf
* tickets_by_issue.png
* tickets_by_state.png

⸻

Testing

Objective

Validate the correctness of analytical measures and pipeline behavior using automated tests.

Test Coverage

* Ticket Volume
* Median Time to Close
* 90th Percentile Time to Close
* Open Backlog
* SLA Achievement
* Repeat-load behavior
* Duplicate ticket handling

Run the Tests

./venv/bin/python -m pytest -v

Test Results

* KPI measure tests: 5 passed.
* Existing pipeline tests: 3 passed.
* Total: 8 tests passed.

The KPI tests use manually created sample datasets with known expected results to verify calculation correctness.

⸻

Docker

Docker support is available for containerizing the application.

Build the Docker Image

docker build -t civicpulse .

Run the Container

docker run --rm civicpulse

⸻

Team & Role Distribution

Team Member	Role	Responsibilities	Tools / Focus Area	GitHub
Pratham Nema	Data Ingestion & QA Lead	Data loading, raw ingestion, schema validation, null and duplicate checks, data quality assurance	Python, ETL, SQL	Pratham Nema
Anagha RK	Data Warehouse & BI Developer	Warehouse schema, fact and dimension tables, data modeling, KPI development	SQL, DuckDB, Data Modeling	Anagha RK
Nihar Tambe	BI Visualization Developer	Dashboard design, interactive filters, data visualization, analytical reporting	Python, Streamlit, Pandas	NiharTambe20
Brahmmarouthu Shashank	BI Visualization & Reporting Analyst	Dashboard development, visual integration, insights documentation, final reporting	BI, Visualization, Markdown	BrahmmarouthuShashank12

