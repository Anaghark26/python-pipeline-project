import csv
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pandas as pd


# TASK_02: Validate all monthly files and group repeated customer/issue tickets.
# Resolve project files relative to this script, independent of the shell's working directory.
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "TB_tickets_Nov25_Oct26"
TARGETS_FILE = DATA_DIR / "TB_tickets_targets.csv"
DATABASE_FILE = PROJECT_DIR / "civicpulse_validated.duckdb"

MANDATORY_FIELDS = (
    "ticket_id",
    "customer_id",
    "created_at",
    "category_id",
    "area_id",
    "state",
)
# Map the source CSV's column names to the normalized fields used by validation.
HEADER_ALIASES = {
    "ticket_id": ("ticket_id",),
    "customer_id": ("customer_id", "cust_id"),
    "created_at": ("created_at", "created"),
    "closed_at": ("closed_at", "closed"),
    "category_id": ("category_id", "issue"),
    "area_id": ("area_id", "area"),
    "state": ("state",),
    "channel": ("channel", "via"),
    "plan": ("plan",),
}
VALID_STATES = {
    "OPEN",
    "CLOSED",
    "IN_PROGRESS",
    "RESOLVED",
    "AWAITING CUSTOMER",
}
REPEAT_WINDOW = timedelta(days=7)
REPEAT_REASON = "ERR_REPEAT_CUSTOMER_ISSUE_WITHIN_7_DAYS"


@dataclass
class TicketCandidate:
    source_file: Path
    raw_row: dict[str, str | None]
    row: dict[str, str | None]
    created_at: datetime


def parse_ts(value: str | None) -> datetime | None:
    if not value or not value.strip():
        return None

    value = value.strip()
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        # The monthly CSVs also contain day-first dates with and without AM/PM.
        for date_format in (
            "%d-%m-%Y %H:%M",
            "%d-%m-%Y %H:%M:%S",
            "%d/%m/%y %I:%M %p",
            "%d/%m/%Y %I:%M %p",
        ):
            try:
                return datetime.strptime(value, date_format)
            except ValueError:
                continue
    raise ValueError(f"Unsupported timestamp: {value!r}")


def create_tables(con: duckdb.DuckDBPyConnection) -> None:
    # Create the pipeline schema on first run; leave existing tables and data intact.
    con.execute("CREATE SEQUENCE IF NOT EXISTS seq_run_id START 1")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id VARCHAR PRIMARY KEY
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS areas (
            area_id VARCHAR PRIMARY KEY
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id VARCHAR NOT NULL,
            customer_id VARCHAR NOT NULL,
            created_at TIMESTAMP NOT NULL,
            closed_at TIMESTAMP,
            category_id VARCHAR NOT NULL,
            area_id VARCHAR NOT NULL,
            state VARCHAR NOT NULL,
            channel VARCHAR,
            plan VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS rejected_records (
            record_id VARCHAR,
            source_file VARCHAR NOT NULL,
            rejection_reason VARCHAR NOT NULL,
            raw_payload VARCHAR NOT NULL,
            rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS run_log (
            run_id INTEGER PRIMARY KEY DEFAULT nextval('seq_run_id'),
            source_file VARCHAR NOT NULL,
            rows_read INTEGER NOT NULL,
            rows_loaded INTEGER NOT NULL,
            rows_set_aside INTEGER NOT NULL,
            logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CHECK (rows_read = rows_loaded + rows_set_aside)
        )
        """
    )


def _column_values(file_path: Path, column_name: str) -> set[str]:
    # Read a single lookup column without loading or printing full ticket records.
    with file_path.open(mode="r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{file_path} is empty or has no CSV header.")
        headers = {
            header.strip().casefold(): header
            for header in reader.fieldnames
            if header and header.strip()
        }
        source_column = headers.get(column_name.casefold())
        if source_column is None:
            raise ValueError(f"{file_path} is missing the {column_name!r} column.")
        return {
            value.strip()
            for row in reader
            if (value := row.get(source_column)) and value.strip()
        }


def seed_reference_tables(
    con: duckdb.DuckDBPyConnection, csv_files: list[Path]
) -> None:
    # Use the targets file and monthly issue values for categories; areas come from the monthly files.
    if not TARGETS_FILE.is_file():
        raise FileNotFoundError(f"Category lookup file not found: {TARGETS_FILE}")

    category_values = _column_values(TARGETS_FILE, "ISSUE")
    area_values = set()
    for file_path in csv_files:
        category_values.update(_column_values(file_path, "ISSUE"))
        area_values.update(_column_values(file_path, "AREA"))

    if not category_values:
        raise ValueError(f"No issue categories found in {TARGETS_FILE}.")
    if not area_values:
        raise ValueError("No area values found in the monthly ticket CSVs.")

    existing_categories = {
        row[0] for row in con.execute("SELECT category_id FROM categories").fetchall()
    }
    new_categories = sorted(category_values - existing_categories)
    if new_categories:
        con.executemany(
            "INSERT INTO categories (category_id) VALUES (?)",
            [(value,) for value in new_categories],
        )

    existing_areas = {
        row[0] for row in con.execute("SELECT area_id FROM areas").fetchall()
    }
    new_areas = sorted(area_values - existing_areas)
    if new_areas:
        con.executemany(
            "INSERT INTO areas (area_id) VALUES (?)",
            [(value,) for value in new_areas],
        )


def _normalize_row(
    raw_row: dict[str, str | None],
    headers: dict[str, str | None],
    source_file: Path,
) -> dict[str, str | None]:
    # Convert source-specific names such as CUST_ID and CREATED to canonical field names.
    normalized = {
        field: raw_row.get(source_column) if source_column else None
        for field, source_column in headers.items()
    }
    missing = [
        field for field in MANDATORY_FIELDS if headers.get(field) is None
    ]
    if missing:
        raise ValueError(
            f"{source_file} is missing required columns: {', '.join(missing)}"
        )
    return normalized


def _map_headers(
    source_headers: list[str | None], source_file: Path
) -> dict[str, str | None]:
    # Resolve each canonical field to its actual CSV header, case-insensitively.
    normalized_headers = {
        header.strip().casefold(): header
        for header in source_headers
        if header and header.strip()
    }
    mapped_headers = {
        field: next(
            (
                normalized_headers[alias]
                for alias in aliases
                if alias in normalized_headers
            ),
            None,
        )
        for field, aliases in HEADER_ALIASES.items()
    }
    missing = [field for field in MANDATORY_FIELDS if mapped_headers[field] is None]
    if missing:
        raise ValueError(
            f"{source_file} is missing required columns: {', '.join(missing)}"
        )
    return mapped_headers


def validate_row(
    row: dict[str, str | None],
    valid_categories: set[str],
    valid_areas: set[str],
    existing_ticket_ids: set[str],
) -> str | None:
    # Apply ordinary row checks first; only rows passing all of them can be grouped as repeats.
    for field in MANDATORY_FIELDS:
        if not (row.get(field) or "").strip():
            return "ERR_MISSING_MANDATORY"

    try:
        created_at = parse_ts(row["created_at"])
        closed_at = parse_ts(row.get("closed_at"))
    except ValueError:
        return "ERR_INVALID_DATE_FORMAT"

    if created_at is None:
        return "ERR_INVALID_CREATED_DATE"

    if row["category_id"].strip().casefold() not in valid_categories:
        return "ERR_INVALID_CATEGORY"
    if row["area_id"].strip().casefold() not in valid_areas:
        return "ERR_INVALID_AREA"
    if row["state"].strip().upper() not in VALID_STATES:
        return "ERR_INVALID_STATUS"

    ticket_id = row["ticket_id"].strip()
    if ticket_id in existing_ticket_ids:
        return "ERR_DUPLICATE_TICKET_ID"
    if closed_at and closed_at < created_at:
        return "ERR_INVALID_DATE_SEQUENCE"

    existing_ticket_ids.add(ticket_id)
    return None


def _find_repeat_groups(
    candidates: list[TicketCandidate],
) -> list[list[TicketCandidate]]:
    # Compare only the already-validated candidates, grouped by customer and issue.
    grouped: dict[tuple[str, str], list[TicketCandidate]] = {}
    for candidate in candidates:
        key = (
            (candidate.row["customer_id"] or "").strip().casefold(),
            (candidate.row["category_id"] or "").strip().casefold(),
        )
        grouped.setdefault(key, []).append(candidate)

    repeat_groups = []
    for customer_issue_candidates in grouped.values():
        customer_issue_candidates.sort(
            key=lambda candidate: (
                candidate.created_at,
                (candidate.row["ticket_id"] or "").strip(),
            )
        )
        start = 0
        while start < len(customer_issue_candidates):
            # Keep each group pairwise: its earliest and latest tickets must be within seven days.
            end = start + 1
            while (
                end < len(customer_issue_candidates)
                and customer_issue_candidates[end].created_at
                - customer_issue_candidates[start].created_at
                <= REPEAT_WINDOW
            ):
                end += 1

            if end - start >= 2:
                repeat_groups.append(customer_issue_candidates[start:end])
                start = end
            else:
                start += 1

    return repeat_groups


def ingest_files(
    con: duckdb.DuckDBPyConnection, file_paths: list[Path]
) -> dict[Path, dict[str, int]]:
    # Resolve and deduplicate paths so every source file is processed at most once.
    paths = list(dict.fromkeys(path.resolve() for path in file_paths))
    if not paths:
        raise ValueError("No monthly ticket CSV files were provided.")

    # Avoid appending duplicate results when the same files are run again.
    processed_files = {
        str(Path(row[0]).resolve())
        for row in con.execute("SELECT source_file FROM run_log").fetchall()
    }
    paths = [path for path in paths if str(path) not in processed_files]
    if not paths:
        return {}

    valid_categories = {
        str(row[0]).strip().casefold()
        for row in con.execute("SELECT category_id FROM categories").fetchall()
    }
    valid_areas = {
        str(row[0]).strip().casefold()
        for row in con.execute("SELECT area_id FROM areas").fetchall()
    }
    existing_ids = {
        str(row[0]).strip()
        for row in con.execute("SELECT ticket_id FROM tickets").fetchall()
    }
    file_stats = {
        path: {"rows_read": 0, "rows_loaded": 0, "rows_set_aside": 0}
        for path in paths
    }
    candidates = []
    rejected_rows = []

    # Validate all files before repeat detection so matching tickets can cross month boundaries.
    for file_path in paths:
        with file_path.open(mode="r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames is None:
                raise ValueError(f"{file_path} is empty or has no CSV header.")
            headers = _map_headers(reader.fieldnames, file_path)

            for raw_row in reader:
                file_stats[file_path]["rows_read"] += 1
                row = _normalize_row(raw_row, headers, file_path)
                reason = validate_row(
                    row, valid_categories, valid_areas, existing_ids
                )
                if reason:
                    rejected_rows.append(
                        (
                            (row.get("ticket_id") or "").strip() or None,
                            str(file_path),
                            reason,
                            json.dumps(raw_row, ensure_ascii=False),
                        )
                    )
                    file_stats[file_path]["rows_set_aside"] += 1
                    continue

                created_at = parse_ts(row["created_at"])
                if created_at is None:
                    raise RuntimeError("A required created_at value was not parsed.")
                candidates.append(
                    TicketCandidate(file_path, raw_row, row, created_at)
                )

    repeat_groups = _find_repeat_groups(candidates)
    grouped_candidate_ids = {
        id(candidate) for group in repeat_groups for candidate in group
    }

    # Only non-repeat candidates are inserted into the accepted tickets table.
    loaded_rows = []
    for candidate in candidates:
        row = candidate.row
        if id(candidate) in grouped_candidate_ids:
            continue

        loaded_rows.append(
            (
                row["ticket_id"].strip(),
                row["customer_id"].strip(),
                candidate.created_at,
                parse_ts(row.get("closed_at")),
                row["category_id"].strip(),
                row["area_id"].strip(),
                row["state"].strip().upper(),
                (row.get("channel") or "").strip() or None,
                (row.get("plan") or "").strip() or None,
            )
        )
        file_stats[candidate.source_file]["rows_loaded"] += 1

    for group in repeat_groups:
        # Store each repeat group as one rejection row with all its IDs and original source rows.
        ticket_ids = [(candidate.row["ticket_id"] or "").strip() for candidate in group]
        source_files = sorted({str(candidate.source_file) for candidate in group})
        rejected_rows.append(
            (
                json.dumps(ticket_ids),
                json.dumps(source_files),
                REPEAT_REASON,
                json.dumps(
                    [candidate.raw_row for candidate in group], ensure_ascii=False
                ),
            )
        )
        for candidate in group:
            file_stats[candidate.source_file]["rows_set_aside"] += 1

    # Check row accounting before writing anything to the database.
    for file_path, stats in file_stats.items():
        if stats["rows_read"] != stats["rows_loaded"] + stats["rows_set_aside"]:
            raise RuntimeError(f"Row reconciliation failed for {file_path}.")

    # Commit accepted tickets, rejections, and per-file counts atomically.
    con.execute("BEGIN TRANSACTION")
    try:
        if loaded_rows:
            con.executemany(
                """
                INSERT INTO tickets (
                    ticket_id, customer_id, created_at, closed_at, category_id,
                    area_id, state, channel, plan
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                loaded_rows,
            )
        if rejected_rows:
            con.executemany(
                """
                INSERT INTO rejected_records (
                    record_id, source_file, rejection_reason, raw_payload
                ) VALUES (?, ?, ?, ?)
                """,
                rejected_rows,
            )
        con.executemany(
            """
            INSERT INTO run_log (
                source_file, rows_read, rows_loaded, rows_set_aside
            ) VALUES (?, ?, ?, ?)
            """,
            [
                (
                    str(file_path),
                    stats["rows_read"],
                    stats["rows_loaded"],
                    stats["rows_set_aside"],
                )
                for file_path, stats in file_stats.items()
            ],
        )
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

    return file_stats


def show_repeat_results(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    # Display group IDs and source files, not raw payloads that may contain customer details.
    rows = con.execute(
        """
        SELECT record_id, source_file
        FROM rejected_records
        WHERE rejection_reason = ?
        ORDER BY rejected_at
        """,
        [REPEAT_REASON],
    ).fetchall()
    result = pd.DataFrame(
        [
            {
                "ticket_ids": json.loads(record_id),
                "source_files": json.loads(source_files),
            }
            for record_id, source_files in rows
        ],
        columns=["ticket_ids", "source_files"],
    )
    print(f"\nREPEAT TICKET GROUPS ({len(result)} total)")
    if not result.empty:
        print(result.head(20).to_string(index=False))
        if len(result) > 20:
            print(f"... {len(result) - 20} more groups are stored in rejected_records.")
    return result


def repeat_statistics(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    # Count repeat tickets from grouped rejections and compare with tickets loaded successfully.
    rows = con.execute(
        """
        SELECT record_id
        FROM rejected_records
        WHERE rejection_reason = ?
        """,
        [REPEAT_REASON],
    ).fetchall()
    repeat_ticket_count = sum(len(json.loads(row[0])) for row in rows)
    loaded_ticket_count = con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    checked_ticket_count = loaded_ticket_count + repeat_ticket_count
    repeat_percentage = (
        round(100.0 * repeat_ticket_count / checked_ticket_count, 1)
        if checked_ticket_count
        else 0.0
    )
    result = pd.DataFrame(
        [
            {
                "checked_tickets": checked_ticket_count,
                "repeat_groups": len(rows),
                "repeat_tickets": repeat_ticket_count,
                "repeat_percentage": repeat_percentage,
            }
        ]
    )
    print("\nREPEAT STATISTICS")
    print(result)
    return result


def main() -> None:
    # Gather every monthly file so repeat groups can be detected across the full period.
    csv_files = sorted(DATA_DIR.glob("TB_tickets_????_??.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No monthly ticket CSVs found in {DATA_DIR}")
    if not TARGETS_FILE.is_file():
        raise FileNotFoundError(f"Category lookup file not found: {TARGETS_FILE}")

    # Open the validation database, creating it if it does not exist yet.
    con = duckdb.connect(str(DATABASE_FILE))
    try:
        create_tables(con)
        # Prepare lookups before validating and ingesting the batch.
        seed_reference_tables(con, csv_files)
        file_stats = ingest_files(con, csv_files)
        for file_path, stats in file_stats.items():
            print(
                f"{file_path.name}: read={stats['rows_read']}, "
                f"loaded={stats['rows_loaded']}, "
                f"set aside={stats['rows_set_aside']}"
            )
        print(
            "Total:",
            f"read={sum(stats['rows_read'] for stats in file_stats.values())},",
            f"loaded={sum(stats['rows_loaded'] for stats in file_stats.values())},",
            f"set aside={sum(stats['rows_set_aside'] for stats in file_stats.values())}",
        )
        show_repeat_results(con)
        repeat_statistics(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
