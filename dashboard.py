from pathlib import Path
import pandas as pd
import streamlit as st

from measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time
)


# Dataset location
DATA_DIR = Path.home() / "Desktop" / "TB_tickets_Nov25_Oct26"


@st.cache_data
def load_data():

    monthly_files = sorted(DATA_DIR.glob("TB_tickets_????_??.csv"))
    targets_file = DATA_DIR / "TB_tickets_targets.csv"

    if not monthly_files:
        raise FileNotFoundError("Monthly ticket CSV files not found.")

    if not targets_file.exists():
        raise FileNotFoundError("SLA targets file not found.")

    tickets = pd.concat(
        [pd.read_csv(file) for file in monthly_files],
        ignore_index=True
    )

    targets = pd.read_csv(targets_file)

    # Standardize column names
    tickets = tickets.rename(columns={
        "TICKET_ID": "ticket_id",
        "CREATED": "created_at",
        "CLOSED": "closed_at",
        "ISSUE": "issue",
        "STATE": "state",
        "PLAN": "plan"
    })

    # Standardize ticket states
    tickets["state"] = (
        tickets["state"].astype("string").str.strip().str.upper()
    )

    return tickets, targets


st.set_page_config(
    page_title="CivicPulse Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("CivicPulse – Service Analytics Dashboard")
st.caption("Broadband Customer Complaint Analysis")

try:
    tickets, targets = load_data()

    # Calculate all five measures
    total = ticket_volume(tickets)
    median = median_time_to_close(tickets)
    p90 = percentile_90_time_to_close(tickets)
    backlog = open_backlog(tickets)
    sla = share_closed_within_allowed_time(tickets, targets)

    st.subheader("Key Performance Indicators")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Tickets", f"{total:,}")
    col2.metric("Median Closure Time", f"{median:.2f} days")
    col3.metric("90th Percentile", f"{p90:.2f} days")
    col4.metric("Open Backlog", f"{backlog:,}")
    col5.metric("SLA Achievement", f"{sla:.2f}%")

    st.divider()

    # Ticket analysis
    left, right = st.columns(2)

    with left:
        st.subheader("Tickets by Issue")
        st.bar_chart(tickets["issue"].value_counts())

    with right:
        st.subheader("Tickets by State")
        st.bar_chart(tickets["state"].value_counts())

except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")