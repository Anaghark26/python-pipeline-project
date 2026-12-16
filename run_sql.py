"""Build dim_category, fact_ticket and daily_tickets in DuckDB from the SQL files in sql/,
check them, then export each table to a CSV file in output/.

Run validation.py first: it creates the validated `tickets` table this pipeline reads.
"""
import sys
from pathlib import Path

import duckdb

PROJECT_DIR = Path(__file__).resolve().parent
SQL_DIR = PROJECT_DIR / "sql"
OUTPUT_DIR = PROJECT_DIR / "output"
DATABASE_FILE = PROJECT_DIR / "civicpulse_validated.duckdb"
TARGETS_FILE = PROJECT_DIR / "TB_tickets_Nov25_Oct26" / "TB_tickets_targets.csv"

# Order matters: the fact table joins the dimension; the daily table reads the fact.
BUILD_ORDER = ["dim_category", "fact_ticket", "daily_tickets"]


def check_sql_file(path: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Missing SQL file: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.lstrip().startswith("--"):
        raise ValueError(f"{path.name} must start with a comment saying what the table holds and its grain.")
    return text


def build_tables(con: duckdb.DuckDBPyConnection, sql_texts: dict) -> None:
    tables = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
    if "tickets" not in tables:
        raise RuntimeError("Table 'tickets' not found. Run validation.py first.")

    con.execute(
        """CREATE OR REPLACE TABLE raw_targets AS
           SELECT ISSUE, CAST(HOME_HRS AS INTEGER) AS HOME_HRS,
                  CAST(BUSINESS_HRS AS INTEGER) AS BUSINESS_HRS
           FROM read_csv(?, all_varchar = true)""",
        [str(TARGETS_FILE)],
    )
    for name in BUILD_ORDER:
        con.execute(sql_texts[name])
        rows = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
        print(f"{name}: {rows:,} rows")


def run_checks(con: duckdb.DuckDBPyConnection) -> None:
    fact_rows, fact_ids = con.execute(
        "SELECT count(*), count(DISTINCT ticket_id) FROM fact_ticket"
    ).fetchone()
    if fact_rows != fact_ids:
        raise RuntimeError("fact_ticket has duplicate ticket_id values.")
    daily_created = con.execute("SELECT sum(tickets_created) FROM daily_tickets").fetchone()[0]
    if daily_created != fact_rows:
        raise RuntimeError(f"daily_tickets created total {daily_created} != fact_ticket rows {fact_rows}.")
    unmapped = con.execute("SELECT count(*) FROM fact_ticket WHERE category_key IS NULL").fetchone()[0]
    if unmapped:
        raise RuntimeError(f"{unmapped} tickets have a category with no match in dim_category.")
    print("Checks passed.")


def export_tables(con: duckdb.DuckDBPyConnection) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    for name in BUILD_ORDER:
        target = OUTPUT_DIR / f"{name}.csv"
        con.execute(f"COPY (SELECT * FROM {name}) TO '{target.as_posix()}' (HEADER, DELIMITER ',')")
        print(f"Exported {target.relative_to(PROJECT_DIR)}")


def main() -> int:
    sql_texts = {name: check_sql_file(SQL_DIR / f"{name}.sql") for name in BUILD_ORDER}
    if not TARGETS_FILE.is_file():
        raise FileNotFoundError(f"Targets file not found: {TARGETS_FILE}")
    if not DATABASE_FILE.is_file():
        raise FileNotFoundError(f"{DATABASE_FILE.name} not found. Run validation.py first.")

    con = duckdb.connect(str(DATABASE_FILE))
    try:
        build_tables(con, sql_texts)
        run_checks(con)
        export_tables(con)  # only reached if all checks passed
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
