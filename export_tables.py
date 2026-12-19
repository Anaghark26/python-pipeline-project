import duckdb
from pathlib import Path

# Connect to the validated database
con = duckdb.connect("civicpulse_validated.duckdb", read_only=True)

# Create output folder
output_dir = Path("output")
output_dir.mkdir(exist_ok=True)

# Export SQL tables to CSV files
tables = [
    "dim_categorys",
    "fact_tickets",
    "daily_ticket"
]

for table in tables:
    output_file = output_dir / f"{table}.csv"

    con.execute(
        f"COPY (SELECT * FROM {table}) "
        f"TO '{output_file.as_posix()}' "
        "(HEADER, DELIMITER ',')"
    )

    print(f"{table}.csv exported successfully")

con.close()
print("All exports completed!")
