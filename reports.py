from pathlib import Path
from datetime import datetime

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
)

from measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time,
)


# Dataset location
PROJECT_DIR = Path(__file__).resolve().parent

DATA_DIR = PROJECT_DIR / "TB_tickets_Nov25_Oct26"

# Report output location
REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)

PDF_FILE = REPORT_DIR / "CivicPulse_Analytics_Report.pdf"


def load_data():
    """Load monthly ticket data and SLA targets."""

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

    tickets = tickets.rename(columns={
        "TICKET_ID": "ticket_id",
        "CREATED": "created_at",
        "CLOSED": "closed_at",
        "ISSUE": "issue",
        "STATE": "state",
        "PLAN": "plan"
    })

    tickets["state"] = (
        tickets["state"].astype("string").str.strip().str.upper()
    )

    return tickets, targets


def create_charts(tickets):
    """Generate charts for the PDF report."""

    issue_chart = REPORT_DIR / "tickets_by_issue.png"
    state_chart = REPORT_DIR / "tickets_by_state.png"

    # Tickets by issue
    issue_counts = (
        tickets["issue"]
        .astype("string")
        .str.strip()
        .str.upper()
        .value_counts()
    )

    plt.figure(figsize=(9, 5))
    issue_counts.plot(kind="bar")
    plt.title("Tickets by Issue")
    plt.xlabel("Issue")
    plt.ylabel("Number of Tickets")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(issue_chart)
    plt.close()

    # Tickets by state
    state_counts = tickets["state"].value_counts()

    plt.figure(figsize=(8, 5))
    state_counts.plot(kind="bar")
    plt.title("Tickets by State")
    plt.xlabel("State")
    plt.ylabel("Number of Tickets")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(state_chart)
    plt.close()

    return issue_chart, state_chart


def generate_report():
    """Generate the CivicPulse analytical PDF report."""

    tickets, targets = load_data()

    # Import and use the five centralized measures
    total = ticket_volume(tickets)
    median = median_time_to_close(tickets)
    p90 = percentile_90_time_to_close(tickets)
    backlog = open_backlog(tickets)
    sla = share_closed_within_allowed_time(tickets, targets)

    issue_chart, state_chart = create_charts(tickets)

    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        str(PDF_FILE),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    elements = []

    # Report heading
    elements.append(
        Paragraph("CivicPulse – Service Analytics Report", styles["Title"])
    )

    elements.append(
        Paragraph(
            "Broadband Customer Complaint Analysis",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"Generated on: {datetime.now().strftime('%d %B %Y')}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 20))

    # Executive summary
    elements.append(
        Paragraph("1. Executive Summary", styles["Heading1"])
    )

    summary = (
        f"This report analyses {total:,} broadband customer tickets. "
        f"The median closure time is {median:.2f} days, "
        f"while the 90th percentile closure time is {p90:.2f} days. "
        f"The current open backlog is {backlog:,} tickets, "
        f"and SLA achievement is {sla:.2f}%."
    )

    elements.append(Paragraph(summary, styles["BodyText"]))
    elements.append(Spacer(1, 20))

    # KPI table
    elements.append(
        Paragraph("2. Key Performance Indicators", styles["Heading1"])
    )

    kpi_data = [
        ["Measure", "Result"],
        ["Total Tickets", f"{total:,}"],
        ["Median Closure Time", f"{median:.2f} days"],
        ["90th Percentile Closure Time", f"{p90:.2f} days"],
        ["Open Backlog", f"{backlog:,}"],
        ["SLA Achievement", f"{sla:.2f}%"],
    ]

    table = Table(kpi_data, colWidths=[300, 150])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 25))

    # Issue analysis
    elements.append(
        Paragraph("3. Tickets by Issue", styles["Heading1"])
    )

    elements.append(
        Image(str(issue_chart), width=6.5 * inch, height=3.5 * inch)
    )

    elements.append(Spacer(1, 20))

    # State analysis
    elements.append(
        Paragraph("4. Tickets by State", styles["Heading1"])
    )

    elements.append(
        Image(str(state_chart), width=6.5 * inch, height=3.5 * inch)
    )

    # Generate PDF
    doc.build(elements)

    print(f"Report generated successfully: {PDF_FILE.resolve()}")


if __name__ == "__main__":
    generate_report()