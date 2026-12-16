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
TARGETS_FILE = (
    PROJECT_DIR / "TB_tickets_Nov25_Oct26" / "TB_tickets_targets.csv"
)

BUILD_ORDER = [
    "dim_category",
    "fact_ticket",
    "daily_tickets",
]


def check_sql_file(path):
    if not path.is_file():
        raise FileNotFoundError(f"Missing SQL file: {path}")

    sql_text = path.read_text(encoding="utf-8")

    if not sql_text.lstrip().startswith("--"):
        raise ValueError(
            f"{path.name} must start with a comment describing its grain."
        )

    return sql_text


def build_tables(con, sql_texts):

    tables = {
        row[0] for row in con.execute("SHOW TABLES").fetchall()
    }

    if "tickets" not in tables:
        raise RuntimeError(
            "Validated tickets table not found. Run validation.py first."
        )

    # Load SLA targets
    con.execute(
        """
        CREATE OR REPLACE TABLE raw_targets AS
        SELECT
            ISSUE,
            TRY_CAST(HOME_HRS AS INTEGER) AS HOME_HRS,
            TRY_CAST(BUSINESS_HRS AS INTEGER) AS BUSINESS_HRS
        FROM read_csv(?, all_varchar = true)
        """,
        [str(TARGETS_FILE)],
    )

    print("raw_targets created successfully.")

    # Execute SQL files in order
    for name in BUILD_ORDER:
        print(f"\nBuilding {name}...")

        con.execute(sql_texts[name])

        rows = con.execute(
            f"SELECT COUNT(*) FROM {name}"
        ).fetchone()[0]

        print(f"{name}: {rows:,} rows")


def run_checks(con):

    fact_rows, fact_ids = con.execute(
        """
        SELECT COUNT(*), COUNT(DISTINCT ticket_id)
        FROM fact_ticket
        """
    ).fetchone()

    if fact_rows != fact_ids:
        raise RuntimeError("Duplicate ticket IDs found.")

    daily_created = con.execute(
        """
        SELECT COALESCE(SUM(tickets_created), 0)
        FROM daily_tickets
        """
    ).fetchone()[0]

    if daily_created != fact_rows:
        raise RuntimeError(
            f"Daily created total {daily_created} "
            f"does not match fact rows {fact_rows}."
        )

    unmapped = con.execute(
        """
        SELECT COUNT(*)
        FROM fact_ticket
        WHERE category_key IS NULL
        """
    ).fetchone()[0]

    if unmapped:
        raise RuntimeError(
            f"{unmapped} tickets have no category mapping."
        )

    print("\nAll validation checks passed!")


def export_tables(con):

    OUTPUT_DIR.mkdir(exist_ok=True)

    for name in BUILD_ORDER:

        target = OUTPUT_DIR / f"{name}.csv"
        safe_path = target.as_posix().replace("'", "''")

        con.execute(
            f"""
            COPY (SELECT * FROM {name})
            TO '{safe_path}'
            (HEADER, DELIMITER ',')
            """
        )

        print(f"Exported: {target.relative_to(PROJECT_DIR)}")


def main():

    sql_texts = {
        name: check_sql_file(SQL_DIR / f"{name}.sql")
        for name in BUILD_ORDER
    }

    if not TARGETS_FILE.is_file():
        raise FileNotFoundError(
            f"Targets file not found: {TARGETS_FILE}"
        )

    if not DATABASE_FILE.is_file():
        raise FileNotFoundError(
            "Database not found. Run validation.py first."
        )

    con = duckdb.connect(str(DATABASE_FILE))

    try:
        build_tables(con, sql_texts)
        run_checks(con)
        export_tables(con)

    finally:
        con.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
