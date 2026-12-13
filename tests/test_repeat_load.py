import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import duckdb

import Loader_and_checks_task_01 as loader


class RepeatLoadTest(unittest.TestCase):
    def test_loading_same_month_twice_keeps_data_row_counts_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            monthly_file = temporary_path / "TB_tickets_2025_11.csv"
            database_file = temporary_path / "repeat_load.duckdb"
            headers = [
                "TICKET_ID",
                "CREATED",
                "CLOSED",
                "ISSUE",
                "AREA",
                "STATE",
                "VIA",
                "CUST_NAME",
                "PHONE",
                "CUST_ID",
                "PLAN",
            ]
            rows = [
                [
                    "T-001", "2025-11-01", "", "Login", "North", "Open",
                    "Web", "Test", "", "C-001", "Basic",
                ],
                [
                    "T-002", "2025-11-02", "", "Payment", "South", "Open",
                    "Web", "Test", "", "C-002", "Basic",
                ],
                [
                    "T-003", "2025-11-03", "", "Login", "East", "Closed",
                    "Phone", "Test", "", "C-003", "Plus",
                ],
                [
                    "T-004", "2025-11-04", "", "Login", "North", "Open",
                    "Web", "Test", "", "", "Basic",
                ],
            ]
            with monthly_file.open("w", newline="", encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(headers)
                writer.writerows(rows)

            argv = [str(loader.__file__), str(monthly_file)]
            with (
                patch.object(loader, "DATABASE_FILE", database_file),
                patch.object(
                    loader,
                    "_valid_reference_values",
                    return_value=(
                        {"login", "payment"},
                        {"north", "south", "east"},
                    ),
                ),
                patch("sys.argv", argv),
            ):
                with redirect_stdout(io.StringIO()):
                    loader.main()
                first_counts = self._get_data_row_counts(database_file)

                with redirect_stdout(io.StringIO()):
                    loader.main()
                second_counts = self._get_data_row_counts(database_file)

            print(
                "Rows after first load: "
                f"loaded={first_counts[0]}, set aside={first_counts[1]}"
            )
            print(
                "Rows after second load: "
                f"loaded={second_counts[0]}, set aside={second_counts[1]}"
            )
            self.assertEqual(first_counts, second_counts)
            self.assertEqual(first_counts, (3, 1))

    def test_validation_failures_are_preserved_with_reason_and_source(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            monthly_file = temporary_path / "TB_tickets_2025_11.csv"
            database_file = temporary_path / "validation.duckdb"
            headers = [
                "TICKET_ID",
                "CREATED",
                "CLOSED",
                "ISSUE",
                "AREA",
                "STATE",
                "CUST_ID",
            ]
            rows = [
                ["T-001", "2025-11-01", "", "Login", "North", "Open", "C-001"],
                ["T-MISSING", "2025-11-02", "", "Login", "North", "Open", ""],
                ["T-EMPTY-DATE", "", "", "Login", "North", "Open", "C-003"],
                ["T-BAD-DATE", "not-a-date", "", "Login", "North", "Open", "C-009"],
                [
                    "T-BAD-CATEGORY", "2025-11-04", "", "__unknown_category__",
                    "North", "Open", "C-004",
                ],
                [
                    "T-BAD-AREA", "2025-11-05", "", "Login",
                    "__unknown_area__", "Open", "C-005",
                ],
                ["T-BAD-STATUS", "2025-11-06", "", "Login", "North", "BROKEN", "C-006"],
                [
                    "T-BAD-SEQUENCE", "2025-11-07", "2025-11-06", "Login",
                    "North", "Closed", "C-007",
                ],
                ["T-001", "2025-11-08", "", "Login", "North", "Open", "C-008"],
            ]
            with monthly_file.open("w", newline="", encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(headers)
                writer.writerows(rows)

            self._load_files(
                database_file,
                [monthly_file],
                categories={"login"},
                areas={"north"},
            )
            with duckdb.connect(str(database_file), read_only=True) as connection:
                loaded_count = connection.execute(
                    "SELECT COUNT(*) FROM task_01_tickets"
                ).fetchone()[0]
                rejected_count = connection.execute(
                    "SELECT COUNT(*) FROM task_01_rejected_rows"
                ).fetchone()[0]
                log = connection.execute(
                    "SELECT source_file, rows_read, rows_loaded, rows_set_aside "
                    "FROM run_log"
                ).fetchone()
                rejects = connection.execute(
                    """
                    SELECT record_id, source_file, rejection_reason, raw_payload
                    FROM task_01_rejected_rows
                    """
                ).fetchall()

            reasons = {record_id: reason for record_id, _, reason, _ in rejects}
            payloads = {
                record_id: raw_payload
                for record_id, _, _, raw_payload in rejects
            }
            self.assertEqual((loaded_count, rejected_count), (1, 8))
            self.assertEqual(log, (str(monthly_file.resolve()), 9, 1, 8))
            self.assertEqual(
                reasons,
                {
                    "T-MISSING": "ERR_MISSING_MANDATORY",
                    "T-EMPTY-DATE": "ERR_INVALID_CREATED_DATE",
                    "T-BAD-DATE": "ERR_INVALID_DATE_FORMAT",
                    "T-BAD-CATEGORY": "ERR_INVALID_CATEGORY",
                    "T-BAD-AREA": "ERR_INVALID_AREA",
                    "T-BAD-STATUS": "ERR_INVALID_STATUS",
                    "T-BAD-SEQUENCE": "ERR_INVALID_DATE_SEQUENCE",
                    "T-001": "ERR_DUPLICATE_TICKET_ID",
                },
            )
            self.assertTrue(
                all(source_file == log[0] for _, source_file, _, _ in rejects)
            )
            self.assertTrue(all(raw_payload for _, _, _, raw_payload in rejects))
            self.assertEqual(json.loads(payloads["T-MISSING"])["CUST_ID"], "")
            self.assertEqual(json.loads(payloads["T-EMPTY-DATE"])["CREATED"], "")

    def test_twelve_months_load_in_forward_and_reverse_order_without_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            source_directory = temporary_path / "monthly"
            source_directory.mkdir()
            headers = [
                "TICKET_ID",
                "CREATED",
                "CLOSED",
                "ISSUE",
                "AREA",
                "STATE",
                "VIA",
                "CUST_NAME",
                "PHONE",
                "CUST_ID",
                "PLAN",
            ]
            months = [
                "2025-11",
                "2025-12",
                "2026-01",
                "2026-02",
                "2026-03",
                "2026-04",
                "2026-05",
                "2026-06",
                "2026-07",
                "2026-08",
                "2026-09",
                "2026-10",
            ]
            monthly_files = []
            for index, month in enumerate(months):
                monthly_file = source_directory / (
                    f"TB_tickets_{month.replace('-', '_')}.csv"
                )
                shared_ticket_id = (
                    "T-DUPLICATE" if index in (0, len(months) - 1)
                    else f"T-{index:02d}-B"
                )
                rows = [
                    [
                        f"T-{index:02d}-A", f"{month}-01", "", "Login", "North",
                        "Open", "Web", "Test", "", f"C-{index:02d}-A", "Basic",
                    ],
                    [
                        shared_ticket_id, f"{month}-02", "", "Payment", "South",
                        "Open", "Web", "Test", "", f"C-{index:02d}-B", "Basic",
                    ],
                ]
                if index == 5:
                    rows.append(
                        [
                            "T-MISSING-CUSTOMER", f"{month}-03", "", "Login",
                            "East", "Open", "Web", "Test", "", "", "Basic",
                        ]
                    )
                with monthly_file.open(
                    "w", newline="", encoding="utf-8"
                ) as csv_file:
                    writer = csv.writer(csv_file)
                    writer.writerow(headers)
                    writer.writerows(rows)
                monthly_files.append(monthly_file)

            forward_database = temporary_path / "forward.duckdb"
            self._load_files(forward_database, monthly_files[:2])
            first_two_summary = self._get_batch_summary(forward_database)
            self.assertEqual(first_two_summary["run_log_rows"], 2)
            self.assertEqual(first_two_summary["unique_sources"], 2)

            self._load_files(forward_database, monthly_files[2:])
            forward_summary = self._get_batch_summary(forward_database)

            reverse_database = temporary_path / "reverse.duckdb"
            self._load_files(reverse_database, list(reversed(monthly_files)))
            reverse_summary = self._get_batch_summary(reverse_database)

            self.assertEqual(forward_summary, reverse_summary)
            self.assertEqual(forward_summary["loaded_rows"], 23)
            self.assertEqual(forward_summary["set_aside_rows"], 2)
            self.assertEqual(forward_summary["run_log_rows"], 12)
            self.assertEqual(forward_summary["unique_sources"], 12)
            self.assertEqual(forward_summary["duplicate_key_groups"], 0)
            self.assertEqual(forward_summary["months_in_table"], 12)
            print(
                "Forward and reverse totals: "
                f"loaded={forward_summary['loaded_rows']}, "
                f"set aside={forward_summary['set_aside_rows']}"
            )

    @staticmethod
    def _load_files(database_file, monthly_files, categories=None, areas=None):
        if categories is None:
            categories = {"login", "payment"}
        if areas is None:
            areas = {"north", "south", "east"}
        with (
            patch.object(loader, "DATABASE_FILE", database_file),
            patch.object(
                loader,
                "_valid_reference_values",
                return_value=(categories, areas),
            ),
            patch(
                "sys.argv",
                [str(loader.__file__)] + [str(path) for path in monthly_files],
            ),
            redirect_stdout(io.StringIO()),
        ):
            loader.main()

    @staticmethod
    def _get_batch_summary(database_file):
        with duckdb.connect(str(database_file), read_only=True) as connection:
            loaded_rows = connection.execute(
                "SELECT COUNT(*) FROM task_01_tickets"
            ).fetchone()[0]
            set_aside_rows = connection.execute(
                "SELECT COUNT(*) FROM task_01_rejected_rows"
            ).fetchone()[0]
            run_log_rows, unique_sources = connection.execute(
                "SELECT COUNT(*), COUNT(DISTINCT source_file) FROM run_log"
            ).fetchone()
            duplicate_key_groups = connection.execute(
                """
                SELECT COUNT(*) FROM (
                    SELECT TRIM(CAST(TICKET_ID AS VARCHAR))
                    FROM task_01_tickets
                    GROUP BY 1
                    HAVING COUNT(*) > 1
                )
                """
            ).fetchone()[0]
            source_files_in_table = connection.execute(
                "SELECT DISTINCT source_file FROM task_01_tickets"
            ).fetchall()
            months_in_table = len(
                {
                    "_".join(Path(source_file[0]).stem.split("_")[-2:])
                    for source_file in source_files_in_table
                }
            )
        return {
            "loaded_rows": loaded_rows,
            "set_aside_rows": set_aside_rows,
            "run_log_rows": run_log_rows,
            "unique_sources": unique_sources,
            "duplicate_key_groups": duplicate_key_groups,
            "months_in_table": months_in_table,
        }

    @staticmethod
    def _get_data_row_counts(database_file):
        with duckdb.connect(str(database_file), read_only=True) as connection:
            loaded_count = connection.execute(
                "SELECT COUNT(*) FROM task_01_tickets"
            ).fetchone()[0]
            set_aside_count = connection.execute(
                "SELECT COUNT(*) FROM task_01_rejected_rows"
            ).fetchone()[0]
        return loaded_count, set_aside_count


if __name__ == "__main__":
    unittest.main()
