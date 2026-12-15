import pandas as pd


# 1. Total Ticket Volume
def ticket_volume(tickets):
    """Calculate the total number of customer tickets."""
    return len(tickets)


# 2. Median Time to Close
def median_time_to_close(tickets):
    """Calculate the median ticket resolution time in days."""

    closed_tickets = tickets[
        tickets["closed_at"].notna()
    ].copy()

    created = pd.to_datetime(
        closed_tickets["created_at"], format="mixed", errors="coerce"
    )

    closed = pd.to_datetime(
        closed_tickets["closed_at"], format="mixed", errors="coerce"
    )

    closing_times = (closed - created).dt.total_seconds() / 86400

    return closing_times.median()


# 3. 90th Percentile Time to Close
def percentile_90_time_to_close(tickets):
    """Calculate the 90th percentile ticket resolution time in days."""

    closed_tickets = tickets[
        tickets["closed_at"].notna()
    ].copy()

    created = pd.to_datetime(
        closed_tickets["created_at"], format="mixed", errors="coerce"
    )

    closed = pd.to_datetime(
        closed_tickets["closed_at"], format="mixed", errors="coerce"
    )

    closing_times = (closed - created).dt.total_seconds() / 86400

    return closing_times.quantile(0.90)


# 4. Open Backlog
def open_backlog(tickets):
    """Calculate the total number of currently open tickets."""

    states = tickets["state"].astype("string").str.strip().str.upper()

    return (states == "OPEN").sum()


# 5. Share of Tickets Closed Within Allowed Time
def share_closed_within_allowed_time(tickets, targets):
    """
    Calculate the percentage of eligible closed tickets
    resolved within their respective SLA targets.

    Resolution time and SLA targets are measured in hours.
    """

    tickets = tickets.copy()
    targets = targets.copy()

    # Normalize issue names
    issue_mapping = {
        "NO CONNECTIVITY": "NO INTERNET",
        "NO INTERNET": "NO INTERNET",
        "INTERNET DOWN": "NO INTERNET",
        "LOW SPEED": "SLOW SPEED",
        "SLOW SPEED": "SLOW SPEED",
        "SPEED ISSUE": "SLOW SPEED",
        "LOS / LINK DOWN": "LINK DOWN",
        "LINK DOWN": "LINK DOWN"
    }

    # Normalize customer plans
    plan_mapping = {
        "HOME": "HOME",
        "HOME 100": "HOME",
        "HOME 300": "HOME",
        "BIZ": "BUSINESS",
        "BUSINESS": "BUSINESS"
    }

    tickets["issue"] = (
        tickets["issue"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    tickets["plan"] = (
        tickets["plan"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    tickets["issue"] = tickets["issue"].replace(issue_mapping)
    tickets["plan"] = tickets["plan"].replace(plan_mapping)

    # Normalize target table
    targets["ISSUE"] = (
        targets["ISSUE"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # Keep only closed tickets with valid dates
    tickets["created_at"] = pd.to_datetime(
        tickets["created_at"], format="mixed", errors="coerce"
    )

    tickets["closed_at"] = pd.to_datetime(
        tickets["closed_at"], format="mixed", errors="coerce"
    )

    closed = tickets[
        tickets["closed_at"].notna() &
        tickets["created_at"].notna()
    ].copy()

    # Calculate resolution time in hours
    closed["resolution_hours"] = (
        closed["closed_at"] - closed["created_at"]
    ).dt.total_seconds() / 3600

    # Prepare SLA target lookup
    targets["HOME_HRS"] = pd.to_numeric(
        targets["HOME_HRS"], errors="coerce"
    )

    targets["BUSINESS_HRS"] = pd.to_numeric(
        targets["BUSINESS_HRS"], errors="coerce"
    )

    target_lookup = targets.set_index("ISSUE")

    # Find the correct SLA target for each ticket
    def get_sla(row):

        if pd.isna(row["issue"]) or pd.isna(row["plan"]):
            return None

        if row["issue"] not in target_lookup.index:
            return None

        if row["plan"] == "HOME":
            return target_lookup.loc[row["issue"], "HOME_HRS"]

        if row["plan"] == "BUSINESS":
            return target_lookup.loc[row["issue"], "BUSINESS_HRS"]

        return None

    closed["allowed_hours"] = closed.apply(get_sla, axis=1)

    # Keep tickets with valid SLA targets and durations
    eligible = closed[
        closed["allowed_hours"].notna() &
        (closed["resolution_hours"] >= 0)
    ]

    if eligible.empty:
        return 0

    # Calculate SLA achievement percentage
    within_sla = (
        eligible["resolution_hours"] <= eligible["allowed_hours"]
    )

    return within_sla.mean() * 100