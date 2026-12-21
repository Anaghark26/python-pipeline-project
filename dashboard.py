from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="CivicPulse Dashboard",
    page_icon="📊",
    layout="wide"
)


# --------------------------------------------------
# DATABASE LOCATION
# --------------------------------------------------

DB_PATH = Path(__file__).parent / "civicpulse_validated.duckdb"


# --------------------------------------------------
# LOAD AND PREPROCESS DATA FROM DUCKDB
# --------------------------------------------------

@st.cache_data
def load_data():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"DuckDB database not found: {DB_PATH}"
        )

    con = duckdb.connect(
        str(DB_PATH),
        read_only=True
    )

    try:

        # Load analytical fact table
        tickets = con.execute(
            "SELECT * FROM fact_tickets"
        ).fetchdf()

    finally:
        con.close()

    # Standardize column names
    tickets = tickets.rename(columns={
        "ticket_id": "ticket_id",
        "customer_id": "customer_id",
        "created_at": "created_at",
        "closed_at": "closed_at",
        "category_id": "issue",
        "area_id": "area",
        "state": "state",
        "channel": "channel",
        "plan": "plan"
    })

    # Convert dates
    tickets["created_at"] = pd.to_datetime(
        tickets["created_at"],
        errors="coerce"
    )

    tickets["closed_at"] = pd.to_datetime(
        tickets["closed_at"],
        errors="coerce"
    )

    # Standardize text columns
    for column in ["issue", "area", "state", "plan", "channel"]:

        if column in tickets.columns:

            tickets[column] = (
                tickets[column]
                .astype("string")
                .str.strip()
                .str.upper()
            )

    # Load SLA targets from CSV
    targets_file = (
        Path(__file__).parent
        / "TB_tickets_Nov25_Oct26"
        / "TB_tickets_targets.csv"
    )

    # Fallback to Desktop dataset folder
    if not targets_file.exists():

        targets_file = (
            Path.home()
            / "Desktop"
            / "TB_tickets_Nov25_Oct26"
            / "TB_tickets_targets.csv"
        )

    if not targets_file.exists():

        raise FileNotFoundError(
            "SLA targets file not found."
        )

    targets = pd.read_csv(targets_file)

    return tickets, targets


# --------------------------------------------------
# DASHBOARD TITLE
# --------------------------------------------------

st.title("CivicPulse – Service Analytics Dashboard")

st.caption(
    "Broadband Customer Complaint Analysis"
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:

    tickets, targets = load_data()

    if tickets.empty:

        st.warning(
            "The fact_tickets table contains no records."
        )

        st.stop()

    if tickets["created_at"].notna().sum() == 0:

        st.error(
            "No valid ticket creation dates were found."
        )

        st.stop()


    # --------------------------------------------------
    # SIDEBAR FILTERS
    # --------------------------------------------------

    st.sidebar.header("Dashboard Filters")


    # Date filter
    min_date = tickets["created_at"].min().date()

    max_date = tickets["created_at"].max().date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )


    # Category filter
    categories = sorted(
        tickets["issue"].dropna().unique().tolist()
    )

    selected_category = st.sidebar.selectbox(
        "Select Category",
        ["All"] + categories
    )


    # Area filter
    areas = sorted(
        tickets["area"].dropna().unique().tolist()
    )

    selected_area = st.sidebar.selectbox(
        "Select Area",
        ["All"] + areas
    )


    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

    filtered_tickets = tickets.copy()


    # Apply date range
    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

        start_date, end_date = selected_dates

        filtered_tickets = filtered_tickets[
            (
                filtered_tickets["created_at"].dt.date
                >= start_date
            )
            &
            (
                filtered_tickets["created_at"].dt.date
                <= end_date
            )
        ]


    # Apply category filter
    if selected_category != "All":

        filtered_tickets = filtered_tickets[
            filtered_tickets["issue"] == selected_category
        ]


    # Apply area filter
    if selected_area != "All":

        filtered_tickets = filtered_tickets[
            filtered_tickets["area"] == selected_area
        ]


    # --------------------------------------------------
    # FILTER SUMMARY
    # --------------------------------------------------

    st.info(
        f"Showing {len(filtered_tickets):,} tickets "
        f"out of {len(tickets):,} total tickets."
    )


    if filtered_tickets.empty:

        st.warning(
            "No tickets match the selected filters."
        )

        st.stop()


    # --------------------------------------------------
    # KEY PERFORMANCE INDICATORS
    # --------------------------------------------------

    st.subheader("Key Performance Indicators")


    total = ticket_volume(
        filtered_tickets
    )


    median = median_time_to_close(
        filtered_tickets
    )


    p90 = percentile_90_time_to_close(
        filtered_tickets
    )


    backlog = open_backlog(
        filtered_tickets
    )


    sla = share_closed_within_allowed_time(
        filtered_tickets,
        targets
    )


    col1, col2, col3, col4, col5 = st.columns(5)


    col1.metric(
        "Total Tickets",
        f"{total:,}"
    )


    col2.metric(
        "Median Closure Time",
        f"{median:.2f} days"
        if pd.notna(median)
        else "N/A"
    )


    col3.metric(
        "90th Percentile",
        f"{p90:.2f} days"
        if pd.notna(p90)
        else "N/A"
    )


    col4.metric(
        "Open Backlog",
        f"{backlog:,}"
    )


    col5.metric(
        "SLA Achievement",
        f"{sla:.2f}%"
        if pd.notna(sla)
        else "N/A"
    )


    st.divider()


    # --------------------------------------------------
    # RANKED TABLE: TICKETS BY CATEGORY
    # --------------------------------------------------

    st.subheader("Ranked Complaint Categories")


    ranked_categories = (
        filtered_tickets["issue"]
        .value_counts()
        .rename_axis("Category")
        .reset_index(name="Ticket Count")
    )


    ranked_categories.insert(
        0,
        "Rank",
        range(
            1,
            len(ranked_categories) + 1
        )
    )


    st.dataframe(
        ranked_categories,
        use_container_width=True,
        hide_index=True
    )


    st.divider()


    # --------------------------------------------------
    # DAILY TICKET TREND
    # --------------------------------------------------

    st.subheader("Daily Ticket Trends")


    daily_trend = (
        filtered_tickets
        .dropna(subset=["created_at"])
        .assign(
            date=lambda df: df["created_at"].dt.date
        )
        .groupby("date")
        .size()
        .reset_index(name="Ticket Count")
    )


    daily_trend = daily_trend.set_index("date")


    st.line_chart(
        daily_trend,
        y="Ticket Count"
    )


    st.divider()


    # --------------------------------------------------
    # ADDITIONAL DISTRIBUTIONS
    # --------------------------------------------------

    left, right = st.columns(2)


    with left:

        st.subheader("Tickets by Category")

        st.bar_chart(
            filtered_tickets["issue"].value_counts()
        )


    with right:

        st.subheader("Tickets by State")

        st.bar_chart(
            filtered_tickets["state"].value_counts()
        )


# --------------------------------------------------
# ERROR HANDLING
# --------------------------------------------------

except Exception as error:

    st.error(
        f"Unable to load dashboard data: {error}"
    )