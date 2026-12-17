
# Python Pipeline Project

## Project Description
A basic Python pipeline project using Python 3.11 or higher.

## Requirements
- Python 3.11+
- Git
- Docker (optional)

## Setup Instructions

Create a virtual environment:

    py -3.11 -m venv .venv

Activate the environment:

    .venv\Scripts\activate

Install dependencies:

    pip install -r requirements.txt

## Run Pipeline

Execute:

    python pipeline.py

## Task 01: Load One Monthly CSV

Run from the project folder:

    .venv\Scripts\python.exe Loader_and_checks_task_01.py

This selects the first monthly CSV in `TB_tickets_Nov25_Oct26`, prints its
column names and first five rows, sets aside rows with blank mandatory fields,
loads the other rows into `task_01_tickets`, and records counts in `run_log`
inside `civicpulse_task_01.duckdb`. Check the reconciliation with:

```sql
SELECT source_file, rows_read, rows_loaded, rows_set_aside
FROM run_log;
```

To load all twelve monthly files in one command:

    .venv\Scripts\python.exe Loader_and_checks_task_01.py --all

The loader rebuilds the combined table from previously logged source files and
the requested files, chooses one deterministic row per `TICKET_ID`, and sets
later duplicate-key rows aside. The table includes a `source_file` column for
month provenance, and the run log keeps one row per source file.

## Task 02: Validate All Monthly CSVs

Run the validator from the project folder:

    .venv\Scripts\python.exe validation.py

It creates or uses `civicpulse_validated.duckdb`, initializes the required
tables, and processes all monthly CSVs in `TB_tickets_Nov25_Oct26` together.
Issue values come from `TB_tickets_targets.csv` plus issues present in the
monthly files; area values are seeded from the monthly files because no
separate area lookup file is provided.

## Repeat-load Test

Run the isolated repeat-load test with:

    .venv\Scripts\python.exe -m unittest discover -s tests -v

It loads the same sample month twice, then tests all twelve months in forward
and reverse order and checks for duplicate ticket IDs. Tests use temporary
DuckDB files and do not modify either project database.

The 7-day check runs after the existing row validations, so rows rejected for
another reason are not included. Passing tickets for the same customer and
issue are grouped when the group's earliest and latest creation times are no
more than 7 days apart. Each matching group is stored as one
`rejected_records` row, with its ticket IDs in the `record_id` JSON array.
Chained matches do not extend a group past the 7-day limit. Files already
recorded in `run_log` are skipped on subsequent runs.

## Docker

Build the Docker image:

    docker build -t python-pipeline .

Run the Docker container:

    docker run --rm python-pipeline

## 👥 Team & Role Distribution

| Team Member | Role | Key Responsibilities & Deliverables | Tools / Focus Area | GitHub |
| :--- | :--- | :--- | :--- | :--- |
| **Pratham Nema** | **Data Ingestion & QA Lead** *(Loader & Checks)* | Building data loading pipelines, raw data ingestion, schema validation, null/duplicate checks, and data quality assurance | ETL / Python / SQL | [Pratham Nema](https://github.com/prathamnema33) |
| **Anagha RK** | **Data Warehouse & BI Developer** *(Warehouse + Measures)* | Designing the data warehouse schema (fact & dimension tables), data modeling, and creating calculated measures/KPIs | SQL / DAX / Data Modeling | [Anagha RK](https://github.com/Anaghark26) |
| **Nihar Tambe** | **BI Visualization Developer** *(Dashboard & Report)* | Designing interactive dashboard layouts, visual storytelling, drill-down filters, and formatting executive reports | Power BI / Tableau | [NiharTambe20](https://github.com/NiharTambe20) |
| Brahmmarouthu Shashank | **BI Visualization & Reporting Analyst** *(Dashboard & Report)* | Developing dashboard pages, integrating warehouse measures into visuals, insights documentation, and final report delivery | Power BI / Tableau / Markdown | [BrahmmarouthuShashank12](https://github.com/shashankvarmabrahmmarouthu-blip) |

## Week 3 
## Task 01 - SQL 

## 1. Project Overview

The objective of this task is to build fact, dimension and daily summary tables using documented SQL files stored in the GitHub repository.

The project uses Python, SQL and DuckDB to create and manage structured data warehouse tables from customer ticket data.

## 2. Task Objectives

*Create a sql/ folder in the project repository.

*Maintain one SQL file for each dimension, fact and daily table.

*Add documentation comments at the beginning of every SQL file.

*Execute all SQL files through a single Python script.

*Successfully create all three tables in DuckDB without errors.

## 3.SQL Tables
### 3.1 Dimension Table – dim_category
#### File: sql/dim_category.sql

Purpose:
Stores category information used for organizing and analyzing customer tickets.

Grain:
One row represents one unique ticket category.

### 3.2 Fact Table – fact_ticket

#### File: sql/fact_ticket.sql

Purpose:
Stores ticket-level information for analyzing customer tickets, their categories, status and other relevant details.

Grain:
One row represents one unique customer ticket.

### 3.3 Daily Summary Table – daily_tickets

#### File: sql/daily_tickets.sql

Purpose:
Stores daily aggregated customer ticket information for reporting and trend analysis.

Grain:
One row represents one reporting date and the applicable grouping dimensions used in the daily aggregation.

## 4,SQL Documentation

Each SQL file starts with a comment explaining the purpose and grain of the table.

Example:

-- dim_category
-- Grain: One row represents one unique ticket category.

Every SQL file contains its corresponding table creation and transformation logic.

## 5. Running the SQL Pipeline

The Python script run_sql.py executes the documented SQL files in the correct order.

Run the following command from the project directory:

### .venv\Scripts\python.exe run_sql.py

The script:

1,Creates the required raw target data.

2,Executes dim_category.sql.

3,Executes fact_ticket.sql.

4,Executes daily_tickets.sql.

5,Displays the number of rows created in each table.

## 6.Verification

After running the pipeline, verify that all three tables exist in DuckDB.

#### SHOW TABLES;

Check the dimension table:

#### SELECT * FROM dim_category LIMIT 10;

Check the fact table:

#### SELECT * FROM fact_ticket LIMIT 10;

Check the daily summary table:

#### SELECT * FROM daily_tickets LIMIT 10;


## Week 3 – KPI Measures, Dashboard & Reporting

### 1. Objective

The objective of Week 3 was to define five key performance indicators (KPIs) in one centralized Python module and use the same calculations across the dashboard and analytical report.

### 2. KPI Measures Implemented

All five measures are implemented in `measures.py`.

| Measure | Description |
|---|---|
| Ticket Volume | Total number of customer tickets. |
| Median Time to Close | Median time taken to close tickets, measured in days. |
| 90th Percentile Time to Close | 90th percentile of ticket closure time, measured in days. |
| Open Backlog | Total number of tickets in the OPEN state. |
| SLA Achievement | Percentage of eligible closed tickets resolved within their applicable SLA targets. |

### 3. Project Files

| File | Description |
|---|---|
| `measures.py` | Contains the centralized implementation of all five KPI measures. |
| `tests/test_measures.py` | Contains unit tests for all five measures using sample data with known expected results. |
| `dashboard.py` | Streamlit dashboard that imports and displays the five KPI measures. |
| `report.py` | Generates an analytical PDF report using the centralized KPI measures. |

### 4. Dashboard Features

The CivicPulse dashboard displays:

- Total Tickets
- Median Closure Time
- 90th Percentile Closure Time
- Open Backlog
- SLA Achievement
- Tickets by Issue
- Tickets by State

### 5. Analytical Report

The separate `report.py` module generates a PDF report using the same KPI calculations from `measures.py`.

This ensures that the dashboard and report use consistent KPI definitions and calculations.

### 6. Testing

Unit tests were created for each of the five measures using a small, manually created dataset with known expected results.

**Test Results:**

- KPI measure tests: 5 passed.
- Existing pipeline tests: 3 passed.
- Total: **8 tests passed.**

Run all tests using:

```bash
./venv/bin/python -m pytest -v
