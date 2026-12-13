import argparse
import json
from pathlib import Path

import duckdb
import pandas as pd

from validation import VALID_STATES, parse_ts


# TASK_01: Load monthly files, set aside invalid rows, and keep ticket IDs unique.
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "TB_tickets_Nov25_Oct26"
DATABASE_FILE = PROJECT_DIR / "civicpulse_task_01.duckdb"
TARGETS_FILE = DATA_DIR / "TB_tickets_targets.csv"
REQUIRED_FIELD_ALIASES = {
    "ticket_id": ("ticket_id",),
    "customer_id": ("customer_id", "cust_id"),
    "created_at": ("created_at", "created"),
    "category_id": ("category_id", "issue"),
    "area_id": ("area_id", "area"),
    "state": ("state",),
}
OPTIONAL_FIELD_ALIASES = {
    "closed_at": ("closed_at", "closed"),
}


def _monthly_files() -> list[Path]:
    files = sorted(path.resolve() for path in DATA_DIR.glob("TB_tickets_????_??.csv"))
    if not files:
        raise FileNotFoundError(f"No monthly ticket CSVs found in {DATA_DIR}")
    return files


def _required_headers(dataframe: pd.DataFrame, source_file: Path) -> dict[str, str]:
    available_headers = {
        column.strip().casefold(): column for column in dataframe.columns
    }
    headers = {
        field: next(
            (available_headers[alias] for alias in aliases if alias in available_headers),
            None,
        )
        for field, aliases in REQUIRED_FIELD_ALIASES.items()
    }
    missing = [field for field, header in headers.items() if header is None]
    if missing:
        raise ValueError(
            f"{source_file} is missing required columns: {', '.join(missing)}"
        )
    return headers


def _column_values(source_file: Path, column_name: str) -> set[str]:
    reader = pd.read_csv(
        source_file, dtype=str, keep_default_na=False, encoding="utf-8-sig"
    )
    headers = {column.strip().casefold(): column for column in reader.columns}
    source_column = headers.get(column_name.casefold())
    if source_column is None:
        raise ValueError(f"{source_file} is missing the {column_name!r} column.")
    return {
        value.strip().casefold()
        for value in reader[source_column]
        if value.strip()
    }


def _valid_reference_values() -> tuple[set[str], set[str]]:
    if not TARGETS_FILE.is_file():
        raise FileNotFoundError(f"Category lookup file not found: {TARGETS_FILE}")

    categories = _column_values(TARGETS_FILE, "ISSUE")
    areas = set()
    for source_file in _monthly_files():
        categories.update(_column_values(source_file, "ISSUE"))
        areas.update(_column_values(source_file, "AREA"))
    return categories, areas


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load one or more monthly ticket CSV files into Task 01."
    )
    parser.add_argument(
        "monthly_files",
        nargs="*",
        type=Path,
        help="CSV file paths; omit to load the first month in the data folder",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        dest="all_months",
        help="load all monthly CSVs in the Task 01 data folder",
    )
    args = parser.parse_args()
    if args.all_months and args.monthly_files:
        parser.error("Pass either --all or explicit monthly file paths, not both.")

    if args.all_months:
        requested_files = _monthly_files()
    elif args.monthly_files:
        requested_files = [path.expanduser().resolve() for path in args.monthly_files]
    else:
        requested_files = _monthly_files()[:1]

    requested_files = list(dict.fromkeys(requested_files))
    for source_file in requested_files:
        if not source_file.is_file():
            raise FileNotFoundError(f"Ticket CSV not found: {source_file}")

    con = duckdb.connect(str(DATABASE_FILE))
    try:
        con.execute("CREATE SEQUENCE IF NOT EXISTS task_01_run_id START 1")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS run_log (
                run_id INTEGER PRIMARY KEY DEFAULT nextval('task_01_run_id'),
                source_file VARCHAR NOT NULL,
                rows_read INTEGER NOT NULL,
                rows_loaded INTEGER NOT NULL,
                rows_set_aside INTEGER NOT NULL,
                logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CHECK (rows_read = rows_loaded + rows_set_aside)
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS task_01_rejected_rows (
                record_id VARCHAR,
                source_file VARCHAR NOT NULL,
                rejection_reason VARCHAR NOT NULL,
                raw_payload VARCHAR NOT NULL,
                rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Re-read previously logged files so the output is rebuilt consistently on every run.
        existing_files = {
            Path(row[0]).expanduser().resolve()
            for row in con.execute("SELECT source_file FROM run_log").fetchall()
        }
        source_files = sorted(
            existing_files.union(requested_files),
            key=lambda path: str(path).casefold(),
        )
        for source_file in source_files:
            if not source_file.is_file():
                raise FileNotFoundError(
                    f"Previously loaded source file is unavailable: {source_file}"
                )

        if not existing_files and "task_01_tickets" in {
            row[0] for row in con.execute("SHOW TABLES").fetchall()
        }:
            existing_rows = con.execute(
                "SELECT COUNT(*) FROM task_01_tickets"
            ).fetchone()[0]
            if existing_rows:
                raise RuntimeError(
                    "task_01_tickets has rows but run_log has no source paths; "
                    "refusing to rebuild without source files."
                )

        file_stats: list[tuple[str, int, int, int]] = []
        rejected_rows = []
        loaded_frames = []
        known_ticket_ids: set[str] = set()
        expected_columns = None
        valid_categories, valid_areas = _valid_reference_values()

        # Sorting source paths makes duplicate-key selection independent of load order.
        for source_file in source_files:
            dataframe = pd.read_csv(
                source_file,
                dtype=str,
                keep_default_na=False,
                encoding="utf-8-sig",
            )
            if expected_columns is None:
                expected_columns = list(dataframe.columns)
            elif list(dataframe.columns) != expected_columns:
                raise ValueError(
                    f"{source_file} has different columns from the other monthly files."
                )
            if any(column.casefold() == "source_file" for column in dataframe.columns):
                raise ValueError(
                    f"{source_file} uses reserved column name 'source_file'."
                )

            headers = _required_headers(dataframe, source_file)
            available_headers = {
                column.strip().casefold(): column for column in dataframe.columns
            }
            optional_headers = {
                field: next(
                    (
                        available_headers[alias]
                        for alias in aliases
                        if alias in available_headers
                    ),
                    None,
                )
                for field, aliases in OPTIONAL_FIELD_ALIASES.items()
            }
            required_columns = list(headers.values())
            missing_required = (
                dataframe[required_columns]
                .apply(lambda column: column.str.strip().eq(""))
                .any(axis=1)
            )
            missing_created_at = (
                dataframe[headers["created_at"]].str.strip().eq("")
            )
            loaded_indices = []
            rows_set_aside = 0

            for row_index, (_, row) in enumerate(dataframe.iterrows()):
                ticket_id = (row.get(headers["ticket_id"]) or "").strip()
                created_at = row.get(headers["created_at"])
                closed_header = optional_headers["closed_at"]
                closed_at = row.get(closed_header) if closed_header else None
                if missing_required.iloc[row_index]:
                    reason = (
                        "ERR_INVALID_CREATED_DATE"
                        if missing_created_at.iloc[row_index]
                        else "ERR_MISSING_MANDATORY"
                    )
                else:
                    try:
                        parsed_created_at = parse_ts(created_at)
                        parsed_closed_at = parse_ts(closed_at)
                    except ValueError:
                        reason = "ERR_INVALID_DATE_FORMAT"
                    else:
                        if parsed_created_at is None:
                            reason = "ERR_INVALID_CREATED_DATE"
                        elif (
                            (row.get(headers["category_id"]) or "").strip().casefold()
                            not in valid_categories
                        ):
                            reason = "ERR_INVALID_CATEGORY"
                        elif (
                            (row.get(headers["area_id"]) or "").strip().casefold()
                            not in valid_areas
                        ):
                            reason = "ERR_INVALID_AREA"
                        elif (
                            (row.get(headers["state"]) or "").strip().upper()
                            not in VALID_STATES
                        ):
                            reason = "ERR_INVALID_STATUS"
                        elif ticket_id in known_ticket_ids:
                            reason = "ERR_DUPLICATE_TICKET_ID"
                        elif parsed_closed_at and parsed_closed_at < parsed_created_at:
                            reason = "ERR_INVALID_DATE_SEQUENCE"
                        else:
                            known_ticket_ids.add(ticket_id)
                            loaded_indices.append(row_index)
                            continue

                rows_set_aside += 1
                rejected_rows.append(
                    (
                        ticket_id or None,
                        str(source_file),
                        reason,
                        json.dumps(row.to_dict(), ensure_ascii=False),
                    )
                )

            loaded_frame = dataframe.iloc[loaded_indices].copy()
            loaded_frame["source_file"] = str(source_file)
            loaded_frames.append(loaded_frame)
            rows_read = len(dataframe)
            rows_loaded = len(loaded_indices)
            if rows_read != rows_loaded + rows_set_aside:
                raise RuntimeError(
                    f"Row reconciliation failed for {source_file}."
                )
            file_stats.append(
                (str(source_file), rows_read, rows_loaded, rows_set_aside)
            )

        # Preview the first file; raw monthly rows stay in the local terminal.
        first_file = source_files[0]
        preview = pd.read_csv(
            first_file,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig",
            nrows=5,
        )
        print(f"Monthly files to load ({len(source_files)}):")
        for source_file in source_files:
            print(f"  {source_file.name}")
        print("Column names:", expected_columns)
        print("First five rows from", first_file.name)
        print(preview.to_string(index=False))

        loaded_dataframe = pd.concat(loaded_frames, ignore_index=True)
        con.register("task_01_loaded_dataframe", loaded_dataframe)
        try:
            con.execute("BEGIN TRANSACTION")
            try:
                con.execute(
                    """
                    CREATE OR REPLACE TABLE task_01_tickets AS
                    SELECT * FROM task_01_loaded_dataframe
                    """
                )
                con.execute("DELETE FROM task_01_rejected_rows")
                if rejected_rows:
                    con.executemany(
                        """
                        INSERT INTO task_01_rejected_rows (
                            record_id, source_file, rejection_reason, raw_payload
                        ) VALUES (?, ?, ?, ?)
                        """,
                        rejected_rows,
                    )
                con.execute("DELETE FROM run_log")
                con.executemany(
                    """
                    INSERT INTO run_log (
                        source_file, rows_read, rows_loaded, rows_set_aside
                    ) VALUES (?, ?, ?, ?)
                    """,
                    file_stats,
                )
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
        finally:
            con.unregister("task_01_loaded_dataframe")
    finally:
        con.close()

    for source_file, rows_read, rows_loaded, rows_set_aside in file_stats:
        print(
            f"{Path(source_file).name}: read={rows_read}, loaded={rows_loaded}, "
            f"set aside={rows_set_aside}"
        )
    print(f"Database: {DATABASE_FILE}")


if __name__ == "__main__":
    main()
