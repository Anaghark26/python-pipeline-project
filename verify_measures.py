from pathlib import Path
import duckdb
import pandas as pd
from measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time
)
# Project paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "civicpulse_validated_backup.duckdb"
DATA_DIR = BASE_DIR / "TB_tickets_Nov25_Oct26"
TARGETS_FILE = DATA_DIR / "TB_tickets_targets.csv"
def main():
    print("CIVICPULSE MEASURES VERIFICATION")
    print("-" * 45)
    # Check required files
    if not DB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database not found: {DB_PATH}")
    if not TARGETS_FILE.exists():
        raise FileNotFoundError(f"SLA targets file not found: {TARGETS_FILE}")
    # Connect to DuckDB
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        # Load validated warehouse tickets
        tickets = con.execute(
            "SELECT * FROM fact_tickets"
        ).df()
    finally:
        con.close()
    # Rename warehouse columns to match measures.py
    tickets = tickets.rename(columns={
        "category_id": "issue"
    })
    # Load SLA targets
    targets = pd.read_csv(TARGETS_FILE)
    print(f"Validated tickets loaded: {len(tickets):,}")
    # Calculate all five measures
    total = ticket_volume(tickets)
    median = median_time_to_close(tickets)
    p90 = percentile_90_time_to_close(tickets)
    backlog = open_backlog(tickets)
    sla = share_closed_within_allowed_time(
        tickets,
        targets
    )
    # Display results
    print("\nANALYTICAL RESULTS")
    print("-" * 45)
    print(f"Total Ticket Volume: {total:,}")
    print(
        f"Median Time to Close: {median:.2f} days"
        if pd.notna(median) else "Median Time to Close: N/A"
    )
    print(
        f"90th Percentile Closure Time: {p90:.2f} days"
        if pd.notna(p90) else "90th Percentile Closure Time: N/A"
    )
    print(f"Open Backlog: {backlog:,}")
    print(f"SLA Achievement: {sla:.2f}%")
    print("\nMeasures verification completed successfully!")
if __name__ == "__main__":
    main()