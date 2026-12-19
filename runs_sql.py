from pathlib import Path
import duckdb

# Project folders
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "civicpulse_validated.duckdb"
SQL_DIR = BASE_DIR / "sql"

# SQL execution order
BUILD_ORDER = [
    "dim_categorys.sql",
    "fact_tickets.sql",
    "daily_ticket.sql"
]


def main():

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    con = duckdb.connect(str(DB_PATH))

    try:
        for filename in BUILD_ORDER:

            sql_file = SQL_DIR / filename

            if not sql_file.exists():
                raise FileNotFoundError(
                    f"SQL file not found: {sql_file}"
                )

            print(f"\nBuilding {filename}...")

            sql_text = sql_file.read_text(encoding="utf-8")
            con.execute(sql_text)

            table_name = filename.replace(".sql", "")

            count = con.execute(
                f"SELECT COUNT(*) FROM {table_name}"
            ).fetchone()[0]

            print(f"{table_name}: {count:,} rows")

        print("\nAll three tables created successfully!")

        print("\nAvailable tables:")

        tables = con.execute("SHOW TABLES").fetchall()

        for table in tables:
            print(table[0])

    finally:
        con.close()


if __name__ == "__main__":
    main()
