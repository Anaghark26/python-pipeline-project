import duckdb
import pandas as pd
from pathlib import Path
import streamlit as st
PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_FILE = PROJECT_DIR / "civicpulse_validated.duckdb"
con = duckdb.connect(str(DATABASE_FILE))
def get_rejected_rows():
    query = """
    SELECT record_id, source_file, rejection_reason, rejected_at
    FROM rejected_records
    ORDER BY rejected_at
    """
    df_rejected_rows = con.execute(query).fetchdf()
    return df_rejected_rows
print("Rejected Rows:")
rejected_rows_df = get_rejected_rows()
print(f"Total rejected records: {len(rejected_rows_df)}")
print(rejected_rows_df.head(20).to_string(index=False))
def display_rejected_rows():
    st.title("Rejected Rows")
    st.write(f"Total rejected records: {len(rejected_rows_df)}")
    st.dataframe(rejected_rows_df)
if __name__ == "__main__":
    display_rejected_rows()