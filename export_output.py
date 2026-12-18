
import duckdb
import pandas as pd
from pathlib import Path

# Database location
DB_PATH = Path("civicpulse_validated.duckdb")

# Output folder
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

# Connect to database
con = duckdb.connect(str(DB_PATH), read_only=True)

# Tables to export
tables = [
    "dim_category",
    "fact_ticket",
    "daily_tickets"
]

for table in tables:

    print(f"\n========== {table} ==========")

    # Get complete table details
    df = con.execute(
        f"SELECT * FROM {table}"
    ).fetchdf()

    # Display output
    print(df.to_string(index=False))

    # Save as CSV
    csv_path = OUTPUT_DIR / f"{table}.csv"
    df.to_csv(csv_path, index=False)

    print(f"\nSaved: {csv_path}")
    print(f"Total rows: {len(df)}")

con.close()

print("\nAll output files exported successfully!")
