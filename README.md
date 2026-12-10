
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
| **[Person 3 Name]** | **BI Visualization Developer** *(Dashboard & Report)* | Designing interactive dashboard layouts, visual storytelling, drill-down filters, and formatting executive reports | Power BI / Tableau | [NiharTambe20](https://github.com/NiharTambe20) |
| ** Brahmmarouthu Shashank ** | **BI Visualization & Reporting Analyst** *(Dashboard & Report)* | Developing dashboard pages, integrating warehouse measures into visuals, insights documentation, and final report delivery | Power BI / Tableau / Markdown | [BrahmmarouthuShashank12](https://github.com/shashankvarmabrahmmarouthu-blip) |

